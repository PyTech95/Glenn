/**
 * Checks that the pieces of the app that are written in different languages still fit together.
 * It needs no Android SDK and no Mac, so it can run anywhere:   npm run check:native
 *
 *   1. every phone function the web part calls (src/lib/native.js) exists on Android and on iPhone;
 *   2. every screen, service and receiver named in the Android manifest has its Java file;
 *   3. every picture, colour and setting file the Android code names exists;
 *   4. every permission the Android code asks the owner for is declared in the manifest;
 *   5. every order the server can send to a phone is handled on Android and on iPhone;
 *   6. every field of the "state" the server answers with is read on Android and on iPhone;
 *   7. the Java files have no syntax mistakes (when a Java compiler is installed).
 *
 * It does NOT replace a real build: only Gradle (Android) and Xcode (iPhone) check the code against
 * the phone systems themselves. The GitHub workflows in .github/workflows do that.
 */
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const root = path.resolve(__dirname, '..');
const read = (file) => fs.readFileSync(path.join(root, file), 'utf8');
const exists = (file) => fs.existsSync(path.join(root, file));
const problems = [];
const notes = [];
const fail = (text) => problems.push(text);

const javaDir = 'native-android/java/pt/glenntek/app';
const javaFiles = fs.readdirSync(path.join(root, javaDir)).filter((name) => name.endsWith('.java'));
const java = Object.fromEntries(javaFiles.map((name) => [name, read(`${javaDir}/${name}`)]));
const allJava = Object.values(java).join('\n');
const manifest = read('native-android/AndroidManifest.xml');
const swiftDir = 'native-ios/App';
const swiftFiles = exists(swiftDir) ? fs.readdirSync(path.join(root, swiftDir)).filter((name) => name.endsWith('.swift')) : [];
const swift = swiftFiles.map((name) => read(`${swiftDir}/${name}`)).join('\n');

// ---- 1. the bridge
const nativeJs = read('src/lib/native.js');
const called = [...new Set([...nativeJs.matchAll(/\bcall\('([A-Za-z]+)'/g)].map((m) => m[1]))].sort();
const androidMethods = new Set([...java['GlenntekNativePlugin.java'].matchAll(/@PluginMethod\s+public void (\w+)\(/g)].map((m) => m[1]));
const iosMethods = new Set([...swift.matchAll(/CAPPluginMethod\(name:\s*"(\w+)"/g)].map((m) => m[1]));
const androidOnly = new Set(JSON.parse((nativeJs.match(/const ANDROID_ONLY = (\[[^\]]*\])/) || ['', '[]'])[1].replace(/'/g, '"')));
if (androidOnly.size === 0) fail('could not read ANDROID_ONLY in src/lib/native.js');
for (const name of called) {
  if (!androidMethods.has(name)) fail(`native.js calls "${name}", which GlenntekNativePlugin.java does not have`);
  if (swift && !androidOnly.has(name) && !iosMethods.has(name)) fail(`native.js calls "${name}", which the iPhone plugin does not have`);
}
for (const name of iosMethods) {
  if (swift && !new RegExp(`@objc\\s+func ${name}\\(`).test(swift)) fail(`the iPhone plugin announces "${name}" but has no such function`);
}
const events = [...new Set([...nativeJs.matchAll(/'(chargerChange|sirenStopped)'/g)].map((m) => m[1]))];
for (const event of events) {
  if (!allJava.includes(`"${event}"`)) fail(`Android never sends the "${event}" event native.js listens for`);
  if (swift && !swift.includes(`"${event}"`)) fail(`iPhone never sends the "${event}" event native.js listens for`);
}

// ---- 2. manifest components
for (const match of manifest.matchAll(/android:name="\.(\w+)"/g)) {
  if (!java[`${match[1]}.java`]) fail(`AndroidManifest.xml names .${match[1]}, but ${match[1]}.java does not exist`);
}
for (const [name, code] of Object.entries(java)) {
  const base = (code.match(/class \w+ extends (\w+)/) || [])[1];
  if (['Service', 'BroadcastReceiver', 'DeviceAdminReceiver', 'Activity', 'BridgeActivity', 'MessagingService'].includes(base)) {
    const cls = name.replace('.java', '');
    if (!manifest.includes(`android:name=".${cls}"`)) fail(`${name} is a ${base} but is not declared in AndroidManifest.xml`);
  }
}

// ---- 3. resources
const resDir = path.join(root, 'native-android', 'res');
const resources = new Set();
for (const folder of fs.readdirSync(resDir)) {
  const type = folder.split('-')[0];
  for (const file of fs.readdirSync(path.join(resDir, folder))) {
    if (type === 'values') {
      for (const m of fs.readFileSync(path.join(resDir, folder, file), 'utf8').matchAll(/<(color|string|style|dimen)\s+name="([^"]+)"/g)) resources.add(`${m[1]}/${m[2].replace(/\./g, '_')}`);
    } else {
      resources.add(`${type}/${file.replace(/\.[^.]+$/, '')}`);
    }
  }
}
// what the Capacitor project template and its libraries bring
['xml/file_paths', 'string/app_name', 'string/title_activity_main', 'style/Theme_AppCompat_Light_DarkActionBar', 'style/Theme_AppCompat_DayNight_NoActionBar', 'style/Theme_SplashScreen'].forEach((name) => resources.add(name));
const xmlFiles = [['AndroidManifest.xml', manifest]];
for (const folder of fs.readdirSync(resDir)) {
  for (const file of fs.readdirSync(path.join(resDir, folder))) {
    if (file.endsWith('.xml')) xmlFiles.push([`res/${folder}/${file}`, fs.readFileSync(path.join(resDir, folder, file), 'utf8')]);
  }
}
for (const [file, text] of xmlFiles) {
  for (const m of text.matchAll(/"@(drawable|mipmap|xml|color|style|string)\/([\w.]+)"|>@(drawable|mipmap|color)\/([\w.]+)</g)) {
    const key = `${m[1] || m[3]}/${(m[2] || m[4]).replace(/\./g, '_')}`;
    if (!resources.has(key)) fail(`${file} uses @${key}, which does not exist in native-android/res`);
  }
}
for (const [name, code] of Object.entries(java)) {
  for (const m of code.matchAll(/\bR\.(drawable|mipmap|xml|color|string|layout|id)\.(\w+)/g)) {
    if (!resources.has(`${m[1]}/${m[2]}`)) fail(`${name} uses R.${m[1]}.${m[2]}, which does not exist in native-android/res`);
  }
}

// ---- 4. permissions
const declared = new Set([...manifest.matchAll(/<uses-permission android:name="android\.permission\.(\w+)"/g)].map((m) => m[1]));
const used = new Set([...allJava.matchAll(/Manifest\.permission\.(\w+)/g)].map((m) => m[1]).concat([...allJava.matchAll(/"android\.permission\.(\w+)"/g)].map((m) => m[1])));
// The code asks Android whether this one is declared and works without it (docs/STORES.md says when to remove it).
const optional = new Set(['REQUEST_IGNORE_BATTERY_OPTIMIZATIONS']);
for (const permission of used) {
  if (!declared.has(permission) && !optional.has(permission)) fail(`the Java code uses the permission ${permission}, which AndroidManifest.xml does not declare`);
}
// A short service is the one kind that needs no permission of its own (it is the fallback in Foreground.java).
const serviceTypes = { camera: 'FOREGROUND_SERVICE_CAMERA', location: 'FOREGROUND_SERVICE_LOCATION', dataSync: 'FOREGROUND_SERVICE_DATA_SYNC', mediaPlayback: 'FOREGROUND_SERVICE_MEDIA_PLAYBACK', shortService: null };
for (const m of manifest.matchAll(/android:foregroundServiceType="([^"]+)"/g)) {
  for (const type of m[1].split('|')) {
    if (!(type in serviceTypes)) fail(`unknown foreground service type "${type}" in AndroidManifest.xml`);
    else if (serviceTypes[type] && !declared.has(serviceTypes[type])) fail(`a service of type "${type}" needs the permission ${serviceTypes[type]}`);
  }
}

// ---- 5 and 6. what the server sends
const backend = path.resolve(root, '..', 'backend');
if (fs.existsSync(path.join(backend, 'app_devices.py'))) {
  const devices = fs.readFileSync(path.join(backend, 'app_devices.py'), 'utf8');
  const push = fs.readFileSync(path.join(backend, 'app_push.py'), 'utf8');
  const orders = [...new Set([...`${devices}\n${push}`.matchAll(/'type':\s*'(device_[a-z_]+)'/g)].map((m) => m[1]))].sort();
  if (orders.length < 4) fail('could not read the orders the server sends (backend/app_devices.py)');
  for (const order of orders) {
    const handled = order === 'device_ping' ? java['PushService.java'].includes('Api.ping(') : java['PushService.java'].includes(`"${order}"`);
    if (!handled) fail(`the server can send the order "${order}", which PushService.java does not handle`);
    if (swift && order !== 'device_lock' && !swift.includes(`"${order}"`)) fail(`the server can send the order "${order}", which the iPhone code does not handle`);
  }
  const stateBody = (devices.match(/def device_state\([\s\S]*?\n\n\n/) || [''])[0];
  const stateKeys = [...new Set([...stateBody.matchAll(/'([a-z_]+)':/g)].map((m) => m[1]))];
  if (stateKeys.length < 5) fail('could not read device_state() in backend/app_devices.py');
  for (const key of stateKeys) {
    if (!java['DeviceState.java'].includes(`"${key}"`)) fail(`the server's state has "${key}", which DeviceState.java does not read`);
  }
  const iosIgnores = new Set(['lock_now', 'threshold', 'siren_on_intruder', 'siren_on_sim']);      // things only Android can do
  for (const key of stateKeys) {
    if (swift && !iosIgnores.has(key) && !swift.includes(`"${key}"`)) fail(`the server's state has "${key}", which the iPhone code does not read`);
  }
  const channel = (push.match(/ALERT_CHANNEL = '([^']+)'/) || [])[1];
  if (channel && !java['Channels.java'].includes(`"${channel}"`)) fail(`the server sends notifications on the channel "${channel}", which Channels.java does not create`);
  const sound = (push.match(/SIREN_SOUND = '([^']+)'/) || [])[1];
  if (swift && sound && !swift.includes(`"${sound}"`)) fail(`the server asks iPhones to play "${sound}", which the iPhone code does not create`);
} else {
  notes.push('backend/ is not next to mobile/: the checks against the server code were skipped');
}

// ---- 7. Java syntax
const javac = spawnSync('javac', ['-version'], { encoding: 'utf8' });
if (javac.status === 0) {
  const out = fs.mkdtempSync(path.join(require('os').tmpdir(), 'glenntek-javac-'));
  const result = spawnSync('javac', ['-proc:none', '-Xmaxerrs', '5000', '-d', out, ...javaFiles.map((name) => path.join(root, javaDir, name))], { encoding: 'utf8' });
  fs.rmSync(out, { recursive: true, force: true });
  const lines = `${result.stderr || ''}`.split('\n');
  // Without the Android SDK every Android class is "not found"; those lines say nothing. Everything else is a real mistake.
  const expected = /error: (cannot find symbol|package [\w.]+ does not exist|method does not override or implement a method from a supertype)/;
  const real = lines.filter((line) => /\.java:\d+: error:/.test(line) && !expected.test(line));
  real.forEach((line) => fail(`Java: ${line.replace(path.join(root, javaDir) + path.sep, '')}`));
  const version = `${javac.stdout || ''}\n${javac.stderr || ''}`.split('\n').find((line) => /^javac /.test(line)) || 'javac';
  notes.push(`Java syntax checked with ${version} (${javaFiles.length} files; whether each Android function exists is only checked by a real Android build)`);
} else {
  notes.push('no Java compiler here: the Java syntax check was skipped');
}

console.log(`Bridge: ${called.length} functions called from native.js, ${androidMethods.size} on Android${swift ? `, ${iosMethods.size} on iPhone` : ' (no iPhone code yet)'}`);
console.log(`Android: ${javaFiles.length} Java files, ${declared.size} permissions, ${resources.size} resources`);
notes.forEach((note) => console.log(`Note: ${note}`));
if (problems.length) {
  console.error(`\n${problems.length} problem(s):`);
  problems.forEach((problem) => console.error(`  - ${problem}`));
  process.exit(1);
}
console.log('All checks passed.');
