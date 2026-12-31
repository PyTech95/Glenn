#!/usr/bin/env python3
"""Gets from Apple what a signed App Store build needs, for one run of the TestFlight workflow.

    python ios-signing.py prepare    before the build
    python ios-signing.py wait       after an upload that worked: waits until Apple has processed the build
    python ios-signing.py cleanup    at the end, always

"prepare" talks to the App Store Connect API with the team's API key and
  1. registers the app's bundle id if it is not there yet, with push and time-sensitive notifications;
  2. asks for a new Apple Distribution certificate (its private key is made here and never leaves the machine);
  3. asks for an App Store provisioning profile for that certificate;
  4. puts the certificate in a temporary keychain and the profile where Xcode looks for it.
"cleanup" removes the profile, revokes the certificate it made and deletes the keychain. Revoking a
distribution certificate does not touch a build that Apple has finished processing, which is why "wait" comes
first. If Apple is slower than "wait" is patient, the certificate and profile stay, and the next run's
"prepare" removes them (it knows them by the profile's name).

A team may only hold a few distribution certificates. When Apple refuses a new one, give this script one the
team already has, as a .p12 file in base64 (APPLE_CERTIFICATE_BASE64) with its password
(APPLE_CERTIFICATE_PASSWORD). Step 2 then uses that one, and "cleanup" leaves it alone.

Why not Xcode's automatic signing: it wants a development profile first, and Apple only makes one for a team
that has at least one test device registered.

Environment: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_FILE (the .p8), SIGN_DIR (a folder for this run's files),
BUNDLE_ID (default pt.glenntek.app), APP_RECORD_WAIT_MINUTES (how long "prepare" looks for the app in App Store
Connect, default 0), BUILD_NUMBER and WAIT_MINUTES (for "wait"), GITHUB_ENV (where the next steps
read IOS_PROFILE_NAME, IOS_SIGN_IDENTITY and APP_RECORD from).
"""
import base64
import json
import os
import pathlib
import platform
import secrets
import subprocess
import sys
import time

import jwt
import requests
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

API = os.environ.get('ASC_API_URL', 'https://api.appstoreconnect.apple.com/v1')
KEY_ID = os.environ['ASC_KEY_ID'].strip()
ISSUER = os.environ['ASC_ISSUER_ID'].strip()
BUNDLE = os.environ.get('BUNDLE_ID', 'pt.glenntek.app')
APP_NAME = os.environ.get('APP_NAME', 'Glenntek')
WORK = pathlib.Path(os.environ['SIGN_DIR'])
STATE = WORK / 'state.json'
KEYCHAIN = WORK / 'signing.keychain-db'
ON_MAC = platform.system() == 'Darwin'
CAPABILITIES = ['PUSH_NOTIFICATIONS', 'USERNOTIFICATIONS_TIMESENSITIVE']
# Profiles this script makes are named "<app> store build <run> temp" (with a certificate made for the run)
# or "... team" (with the team's own certificate, which is never removed).
PROFILE_PREFIX = f'{APP_NAME} store build '


class AppleError(RuntimeError):
    pass


def token():
    now = int(time.time())
    key = pathlib.Path(os.environ['ASC_KEY_FILE']).read_text().replace('\r', '')
    return jwt.encode({'iss': ISSUER, 'iat': now, 'exp': now + 900, 'aud': 'appstoreconnect-v1'},
                      key, algorithm='ES256', headers={'kid': KEY_ID, 'typ': 'JWT'})


def call(method, path, body=None, params=None):
    reply = requests.request(method, API + path, headers={'Authorization': 'Bearer ' + token()},
                             json=body, params=params, timeout=90)
    if reply.status_code >= 400:
        try:
            problems = '; '.join(f"{e.get('title', '')}: {e.get('detail', '')}" for e in reply.json().get('errors', []))
        except ValueError:
            problems = reply.text[:300]
        raise AppleError(f'{method} {path} answered {reply.status_code}. {problems}')
    return reply.json() if reply.content else {}


def save_state(**values):
    state = load_state()
    state.update(values)
    STATE.write_text(json.dumps(state))


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def tell_next_steps(name, value):
    target = os.environ.get('GITHUB_ENV')
    if target:
        with open(target, 'a') as handle:
            handle.write(f'{name}={value}\n')


def run(*command):
    """Runs a system tool. A failure is reported by the tool's name only: its arguments can hold a password."""
    done = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if done.returncode:
        what = ' '.join(pathlib.Path(part).name for part in command[:2])
        raise AppleError(f'"{what}" failed with exit code {done.returncode}. {done.stderr.strip()[:300]}')


def signing_name(found):
    """"Apple Distribution" or "iPhone Distribution": how Xcode is told which certificate to sign with."""
    names = found.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    return str(names[0].value).split(':')[0].strip() if names else 'Apple Distribution'


def bundle_id():
    found = call('GET', '/bundleIds', params={'filter[identifier]': BUNDLE, 'limit': 200})
    for item in found.get('data', []):
        if item['attributes']['identifier'] == BUNDLE:
            print(f'Bundle id {BUNDLE}: already registered.')
            return item['id']
    made = call('POST', '/bundleIds', {'data': {'type': 'bundleIds', 'attributes': {
        'identifier': BUNDLE, 'name': APP_NAME, 'platform': 'IOS'}}})
    print(f'Bundle id {BUNDLE}: registered now.')
    return made['data']['id']


def capabilities(bundle):
    have = {item['attributes']['capabilityType']
            for item in call('GET', f'/bundleIds/{bundle}/bundleIdCapabilities').get('data', [])}
    for kind in CAPABILITIES:
        if kind in have:
            print(f'Capability {kind}: on.')
            continue
        call('POST', '/bundleIdCapabilities', {'data': {
            'type': 'bundleIdCapabilities', 'attributes': {'capabilityType': kind},
            'relationships': {'bundleId': {'data': {'type': 'bundleIds', 'id': bundle}}}}})
        print(f'Capability {kind}: switched on.')


def remove_leftovers():
    """Removes what an earlier run left at Apple because the build was still being processed."""
    try:
        listed = call('GET', '/profiles', params={'filter[profileType]': 'IOS_APP_STORE', 'limit': 200}).get('data', [])
        for item in listed:
            name = item['attributes'].get('name', '')
            if not name.startswith(PROFILE_PREFIX):
                continue
            certificates = []
            if name.endswith(' temp'):
                certificates = [one['id'] for one in call('GET', f"/profiles/{item['id']}/certificates").get('data', [])]
            call('DELETE', f"/profiles/{item['id']}")
            for one in certificates:
                call('DELETE', f'/certificates/{one}')
            print(f'Removed what an earlier run left: the profile "{name}"' +
                  (' and its certificate.' if certificates else '.'))
    except (AppleError, requests.RequestException) as problem:
        print(f'::warning::Could not look for what earlier runs left at Apple ({problem}).')


def app_record():
    """Looks for the app in App Store Connect. A new one can take a moment to show, so it looks for a while."""
    minutes = float(os.environ.get('APP_RECORD_WAIT_MINUTES', '0'))
    started = time.time()
    told = False
    while True:
        found = call('GET', '/apps', params={'filter[bundleId]': BUNDLE, 'limit': 5})
        match = [item for item in found.get('data', []) if item['attributes'].get('bundleId') == BUNDLE]
        if match or time.time() - started >= minutes * 60:
            break
        if not told:
            print(f'App record in App Store Connect: not there yet. Looking again for up to {minutes:g} minutes '
                  '(Apps > "+" > New App).', flush=True)
            told = True
        time.sleep(float(os.environ.get('WAIT_STEP_SECONDS', '30')))
    there = bool(match)
    if there:
        save_state(app=match[0]['id'])
    tell_next_steps('APP_RECORD', 'yes' if there else 'missing')
    print('App record in App Store Connect: ' + ('found.' if there else
          'MISSING. The build is made and signed, but the upload needs it: Apps > "+" > New App.'))


def own_certificate():
    """The team's own .p12, when one was given: returns (file, password), else None."""
    encoded = ''.join(os.environ.get('APPLE_CERTIFICATE_BASE64', '').split())
    if not encoded:
        return None
    package = WORK / 'dist.p12'
    package.write_bytes(base64.b64decode(encoded))
    return package, os.environ.get('APPLE_CERTIFICATE_PASSWORD', '')


def existing_certificate(package, password):
    """Finds at Apple the certificate that is inside the team's .p12."""
    try:
        _, inside, _ = pkcs12.load_key_and_certificates(package.read_bytes(), password.encode() or None)
    except ValueError as problem:
        raise AppleError(f'APPLE_CERTIFICATE_BASE64 could not be opened with APPLE_CERTIFICATE_PASSWORD ({problem}).')
    if inside is None:
        raise AppleError('APPLE_CERTIFICATE_BASE64 holds no certificate.')
    for item in call('GET', '/certificates', params={'limit': 200}).get('data', []):
        attributes = item['attributes']
        try:
            same = int(attributes.get('serialNumber') or '0', 16) == inside.serial_number
        except ValueError:
            same = False
        if same:
            if attributes.get('certificateType') not in ('DISTRIBUTION', 'IOS_DISTRIBUTION'):
                raise AppleError(f"The certificate in APPLE_CERTIFICATE_BASE64 is of the type {attributes.get('certificateType')}; "
                                 'an App Store build needs a distribution certificate.')
            print('Certificate: the team\'s own, ' + str(attributes.get('displayName', '')) +
                  ', valid until ' + str(attributes.get('expirationDate', ''))[:10] + '.')
            return item['id'], signing_name(inside)
    raise AppleError('The certificate in APPLE_CERTIFICATE_BASE64 is not among this team\'s certificates at Apple '
                     '(revoked, expired, or from another team).')


def certificate():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    request = x509.CertificateSigningRequestBuilder().subject_name(x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, f'{APP_NAME} build'),
        x509.NameAttribute(NameOID.COUNTRY_NAME, 'PT')])).sign(key, hashes.SHA256())
    try:
        made = call('POST', '/certificates', {'data': {'type': 'certificates', 'attributes': {
            'certificateType': 'DISTRIBUTION',
            'csrContent': request.public_bytes(serialization.Encoding.PEM).decode()}}})
    except AppleError as problem:
        raise AppleError(f'Apple did not make a new distribution certificate. {problem} '
                         'If the team already holds as many as Apple allows, add the secrets APPLE_CERTIFICATE_BASE64 and '
                         'APPLE_CERTIFICATE_PASSWORD (a distribution certificate the team already uses, as a .p12) and run again. '
                         'If Apple answered 403, the API key needs the role Admin or App Manager.')
    identifier = made['data']['id']
    save_state(certificate=identifier)
    content = base64.b64decode(made['data']['attributes']['certificateContent'])
    loaded = x509.load_der_x509_certificate(content)
    (WORK / 'key.pem').write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
    (WORK / 'cert.pem').write_bytes(loaded.public_bytes(serialization.Encoding.PEM))
    print('Certificate: new for this run, ' + str(made['data']['attributes'].get('displayName', '')) +
          ', valid until ' + str(made['data']['attributes'].get('expirationDate', ''))[:10] + '.')
    return identifier, signing_name(loaded)


def keychain(own=None):
    if not ON_MAC:
        print('Keychain: skipped (not a Mac).')
        return
    password = secrets.token_hex(16)
    if own:
        package, bundle_password = own
    else:
        bundle_password = secrets.token_hex(16)
        package = WORK / 'dist.p12'
        # The system's own openssl writes the older PKCS12 format that the keychain reads.
        run('/usr/bin/openssl', 'pkcs12', '-export', '-inkey', str(WORK / 'key.pem'), '-in', str(WORK / 'cert.pem'),
            '-out', str(package), '-passout', 'pass:' + bundle_password, '-name', f'{APP_NAME} build')
    run('security', 'create-keychain', '-p', password, str(KEYCHAIN))
    run('security', 'set-keychain-settings', '-lut', '21600', str(KEYCHAIN))
    run('security', 'unlock-keychain', '-p', password, str(KEYCHAIN))
    run('security', 'import', str(package), '-P', bundle_password, '-A', '-t', 'cert', '-f', 'pkcs12', '-k', str(KEYCHAIN))
    run('security', 'set-key-partition-list', '-S', 'apple-tool:,apple:,codesign:', '-s', '-k', password, str(KEYCHAIN))
    run('security', 'list-keychains', '-d', 'user', '-s', str(KEYCHAIN), 'login.keychain-db')
    for name in ('key.pem', 'dist.p12'):
        (WORK / name).unlink(missing_ok=True)
    listed = subprocess.run(['security', 'find-identity', '-v', '-p', 'codesigning', str(KEYCHAIN)],
                            capture_output=True, text=True).stdout
    if 'Distribution' not in listed:
        raise AppleError('The certificate did not arrive in the keychain as a signing identity:\n' + listed)
    print('Keychain: the certificate is in place.')


def profile(bundle, cert, kind):
    name = f'{PROFILE_PREFIX}{os.environ.get("GITHUB_RUN_ID", int(time.time()))} {kind}'
    made = call('POST', '/profiles', {'data': {
        'type': 'profiles', 'attributes': {'name': name, 'profileType': 'IOS_APP_STORE'},
        'relationships': {'bundleId': {'data': {'type': 'bundleIds', 'id': bundle}},
                          'certificates': {'data': [{'type': 'certificates', 'id': cert}]}}}})
    save_state(profile=made['data']['id'])
    attributes = made['data']['attributes']
    content = base64.b64decode(attributes['profileContent'])
    home = pathlib.Path.home()
    for folder in (home / 'Library/MobileDevice/Provisioning Profiles',
                   home / 'Library/Developer/Xcode/UserData/Provisioning Profiles'):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{attributes['uuid']}.mobileprovision").write_bytes(content)
    save_state(profile_uuid=attributes['uuid'])
    tell_next_steps('IOS_PROFILE_NAME', attributes['name'])
    print(f"Profile: {attributes['name']}.")


def prepare():
    WORK.mkdir(parents=True, exist_ok=True)
    remove_leftovers()
    bundle = bundle_id()
    capabilities(bundle)
    app_record()
    own = own_certificate()
    cert, name = existing_certificate(*own) if own else certificate()
    tell_next_steps('IOS_SIGN_IDENTITY', name)
    keychain(own)
    profile(bundle, cert, 'team' if own else 'temp')


def wait():
    """After an upload: waits until Apple has processed the build, so that removing the certificate cannot disturb it."""
    state = load_state()
    build = os.environ.get('BUILD_NUMBER', '').strip()
    minutes = float(os.environ.get('WAIT_MINUTES', '25'))
    seen = None
    started = time.time()
    while state.get('app') and build and time.time() - started < minutes * 60:
        try:
            listed = call('GET', '/builds', params={'filter[app]': state['app'], 'filter[version]': build,
                                                   'sort': '-uploadedDate', 'limit': 1}).get('data', [])
            now = listed[0]['attributes'].get('processingState', 'unknown') if listed else 'not listed yet'
        except (AppleError, requests.RequestException) as problem:
            now = f'no answer from Apple ({problem})'
        if now != seen:
            print(f'Build {build} at Apple: {now}.', flush=True)
            seen = now
        if now == 'VALID':
            print('Apple has processed the build. It is in App Store Connect > the app > TestFlight.')
            return
        if now in ('FAILED', 'INVALID'):
            raise AppleError(f'Apple could not process build {build} ({now}). The reason is in the email Apple sends '
                             'to the account, and in App Store Connect > the app > TestFlight.')
        time.sleep(float(os.environ.get('WAIT_STEP_SECONDS', '30')))
    save_state(keep=True)
    print(f'::warning::The upload worked, but Apple had not finished processing the build after {minutes:g} minutes. '
          'This run\'s certificate and profile stay at Apple so that the build is not disturbed; the next run removes them.')


def cleanup():
    state = load_state()
    for kind, path in (('profile', '/profiles/'), ('certificate', '/certificates/')):
        if state.get(kind) and not state.get('keep'):
            try:
                call('DELETE', path + state[kind])
                print(f'Removed this run\'s {kind} at Apple.')
            except (AppleError, requests.RequestException) as problem:
                print(f'::warning::Could not remove this run\'s {kind} at Apple ({problem}). '
                      'Remove it by hand in developer.apple.com > Certificates, IDs & Profiles.')
    if state.get('profile_uuid'):
        home = pathlib.Path.home()
        for folder in ('Library/MobileDevice/Provisioning Profiles', 'Library/Developer/Xcode/UserData/Provisioning Profiles'):
            (home / folder / f"{state['profile_uuid']}.mobileprovision").unlink(missing_ok=True)
    if ON_MAC and KEYCHAIN.exists():
        subprocess.run(['security', 'delete-keychain', str(KEYCHAIN)], check=False)
    for name in ('key.pem', 'cert.pem', 'dist.p12', 'state.json'):
        (WORK / name).unlink(missing_ok=True)


if __name__ == '__main__':
    action = sys.argv[1] if len(sys.argv) > 1 else ''
    try:
        {'prepare': prepare, 'wait': wait, 'cleanup': cleanup}[action]()
    except KeyError:
        sys.exit('Use: ios-signing.py prepare | wait | cleanup')
    except (AppleError, requests.RequestException) as problem:
        print(f'::error::{problem}')
        sys.exit(1)
