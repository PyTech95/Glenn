/**
 * Builds the Android app from scratch.
 *
 *   node scripts/build-android.cjs debug      -> an .apk to install on a phone for testing
 *   node scripts/build-android.cjs release    -> a signed .apk (needs android/keystore.properties)
 *   node scripts/build-android.cjs bundle     -> a signed .aab for Google Play
 *
 * Needs on this computer: Node 22+, JDK 21 and the Android SDK (Android Studio installs both;
 * set ANDROID_HOME if the SDK is not in the usual place).
 */
const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const kind = process.argv[2] || 'debug';
const tasks = { debug: 'assembleDebug', release: 'assembleRelease', bundle: 'bundleRelease' };
if (!tasks[kind]) {
  console.error('Use: node scripts/build-android.cjs debug | release | bundle');
  process.exit(1);
}
const run = (command, cwd = root) => {
  console.log(`\n> ${command}`);
  execSync(command, { cwd, stdio: 'inherit' });
};

if (!process.env.VITE_API_URL && !fs.existsSync(path.join(root, '.env.production')) && !fs.existsSync(path.join(root, '.env'))) {
  console.log('NOTE: VITE_API_URL is not set, so the app will talk to https://glenntek.pt (see .env.example).');
}
run('npx vite build');
if (!fs.existsSync(path.join(root, 'android'))) run('npx cap add android');
run('npx cap sync android');
run('node scripts/apply-native.cjs');
if (kind !== 'debug' && !fs.existsSync(path.join(root, 'android', 'keystore.properties'))) {
  console.error('\nandroid/keystore.properties is missing: a release build must be signed. See docs/SETUP.md, "Signing".');
  process.exit(1);
}
const gradlew = process.platform === 'win32' ? 'gradlew.bat' : './gradlew';
run(`${gradlew} ${tasks[kind]}`, path.join(root, 'android'));

const out = path.join(root, 'android', 'app', 'build', 'outputs');
const where = { debug: 'apk/debug/app-debug.apk', release: 'apk/release/app-release.apk', bundle: 'bundle/release/app-release.aab' }[kind];
console.log(`\nBuilt: ${path.relative(root, path.join(out, where))}`);
