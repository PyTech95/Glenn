// Glenntek on iPhone, part 1 of 2: the app's start-up and the phone's own share of theft protection.
//
// scripts/apply-ios.cjs copies this file and SceneDelegate.swift over the two files of the same name that
// Capacitor generates. Everything is kept in those two files on purpose: they are already part of the Xcode
// project, so nothing has to be added to the project by hand.
//
// What an iPhone can and cannot do for a stolen phone (Apple's rules, not a choice made here):
//   can     report where it is, also with the app closed (permission "Always")
//   can     sound an alert when its owner asks from another phone (a notification with the app's siren sound)
//   can     run the movement alarm while the app is on screen
//   cannot  see wrong passcodes, use the camera behind the lock screen, or lock itself:
//           for those the app points the owner to Apple's Find My.
import UIKit
import Capacitor
import CoreLocation
import AVFoundation
import UserNotifications

@UIApplicationMain
class AppDelegate: UIResponder, UIApplicationDelegate {

    var window: UIWindow?

    func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        GlenntekPhone.shared.start()
        return true
    }

    // Apple gave this phone its push address. Capacitor's push plugin hears it through the notification below
    // and hands it to the web part of the app; the phone also sends it to the server by itself.
    func application(_ application: UIApplication, didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data) {
        NotificationCenter.default.post(name: .capacitorDidRegisterForRemoteNotifications, object: deviceToken)
        GlenntekPhone.shared.pushAddressChanged(deviceToken)
    }

    func application(_ application: UIApplication, didFailToRegisterForRemoteNotificationsWithError error: Error) {
        NotificationCenter.default.post(name: .capacitorDidFailToRegisterForRemoteNotifications, object: error)
    }

    // A push message marked "content-available": iOS gives the app about 30 seconds to act on it,
    // also when the app is closed. This is how an order from the owner reaches the phone.
    func application(_ application: UIApplication, didReceiveRemoteNotification userInfo: [AnyHashable: Any],
                     fetchCompletionHandler completionHandler: @escaping (UIBackgroundFetchResult) -> Void) {
        GlenntekPhone.shared.order(userInfo) { handled in
            completionHandler(handled ? .newData : .noData)
        }
    }

    func application(_ application: UIApplication,
                     configurationForConnecting connectingSceneSession: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let config = UISceneConfiguration(name: "Default Configuration", sessionRole: connectingSceneSession.role)
        config.delegateClass = SceneDelegate.self
        return config
    }
}

/// A little extra running time from iOS, so a report that started gets through after the app left the screen.
private final class BackgroundTime {
    private var task = UIBackgroundTaskIdentifier.invalid

    init() {
        task = UIApplication.shared.beginBackgroundTask(withName: "glenntek-report") { [weak self] in
            self?.end()
        }
    }

    func end() {
        if task == .invalid { return }
        UIApplication.shared.endBackgroundTask(task)
        task = .invalid
    }
}

/// The phone's own share of theft protection. One instance for the whole app; used on the main thread only.
///
/// The web part of the app tells it which account and which protected device this iPhone is (through
/// GlenntekNativePlugin, in SceneDelegate.swift). From then on it reports to the Glenntek API by itself.
/// Every answer carries a "state" (see device_state() in backend/app_devices.py) with what the owner wants now.
final class GlenntekPhone: NSObject, CLLocationManagerDelegate {
    static let shared = GlenntekPhone()

    /// The siren as a sound file. The server names this file in the notification that makes a lost iPhone ring
    /// (SIREN_SOUND in backend/app_push.py), and the app plays the same file itself.
    static let sirenFile = "glenntek-siren.wav"

    enum SirenReason { case remote, alarm, test }

    private enum Key {
        static let api = "glenntek.api"
        static let token = "glenntek.token"
        static let deviceId = "glenntek.device_id"
        static let deviceKey = "glenntek.device_key"
        static let enabled = "glenntek.enabled"
        static let lang = "glenntek.lang"
        static let alert = "glenntek.alert"
        static let lostMessage = "glenntek.lost_message"
        static let contactPhone = "glenntek.contact_phone"
        static let sirenStopPending = "glenntek.siren_stop_pending"
        static let pushAddress = "glenntek.push_address"
        static let askedAlways = "glenntek.asked_always"
    }

    private let store = UserDefaults.standard
    private let locator = CLLocationManager()
    private var player: AVAudioPlayer?
    private var sirenLimit: Timer?
    private var sirenReason = SirenReason.remote
    private var lastReport = Date.distantPast
    private var closeWatchUntil: Date?
    private var closeWatchEnd: Timer?
    private var waitingForLocation: [(CLLocation?) -> Void] = []
    private var waitingForAnswer: [() -> Void] = []
    private var started = false

    /// The bridge to the web part of the app, for the events "chargerChange" and "sirenStopped".
    weak var plugin: CAPPlugin?

    // MARK: what the phone remembers

    var api: String { store.string(forKey: Key.api) ?? "" }
    var token: String { store.string(forKey: Key.token) ?? "" }
    var deviceId: String { store.string(forKey: Key.deviceId) ?? "" }
    /// The key this iPhone was given when it was protected. Its reports are accepted with it even after the
    /// account's sign-in on this phone has ended, as happens when the owner of a stolen phone changes the password
    /// (see reporting_phone() in backend/app_devices.py).
    var deviceKey: String { store.string(forKey: Key.deviceKey) ?? "" }
    var enabled: Bool { store.bool(forKey: Key.enabled) }
    var signedIn: Bool { !api.isEmpty && !token.isEmpty }
    var canReport: Bool { !api.isEmpty && (!token.isEmpty || !deviceKey.isEmpty) }
    var configured: Bool { canReport && !deviceId.isEmpty }
    var protecting: Bool { enabled && configured }
    var onAlert: Bool { store.bool(forKey: Key.alert) }
    var sirenSounding: Bool { player?.isPlaying ?? false }

    func remember(api: String, token: String) {
        store.set(api, forKey: Key.api)
        store.set(token, forKey: Key.token)
    }

    func remember(deviceId: String?, deviceKey: String?, enabled: Bool?, lostMessage: String?, contactPhone: String?, lang: String?) {
        if let deviceId = deviceId {
            store.set(deviceId, forKey: Key.deviceId)
            if deviceId.isEmpty { store.removeObject(forKey: Key.deviceKey) }      // no device, no key
        }
        if let deviceKey = deviceKey, !deviceKey.isEmpty { store.set(deviceKey, forKey: Key.deviceKey) }
        if let enabled = enabled { store.set(enabled, forKey: Key.enabled) }
        if let lostMessage = lostMessage { store.set(lostMessage, forKey: Key.lostMessage) }
        if let contactPhone = contactPhone { store.set(contactPhone, forKey: Key.contactPhone) }
        if let lang = lang { store.set(lang == "en" ? "en" : "pt", forKey: Key.lang) }
    }

    /// Signing out: the phone forgets the account and stops reporting.
    func forget() {
        [Key.token, Key.deviceId, Key.deviceKey, Key.alert, Key.sirenStopPending, Key.lostMessage, Key.contactPhone].forEach { store.removeObject(forKey: $0) }
        store.set(false, forKey: Key.enabled)
        endCloseWatch()
        stopSiren(tellServer: false)
        follow()
    }

    // MARK: start

    func start() {
        if started { return }
        started = true
        locator.delegate = self
        UIDevice.current.isBatteryMonitoringEnabled = true
        NotificationCenter.default.addObserver(self, selector: #selector(chargerChanged), name: UIDevice.batteryStateDidChangeNotification, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(checkIn), name: UIApplication.didBecomeActiveNotification, object: nil)
        DispatchQueue.global(qos: .utility).async { GlenntekPhone.writeSirenFile() }
        follow()
        listenForOrders()
    }

    /// Asks Apple for this iPhone's push address. Orders from the owner are silent messages, which need no
    /// permission from the person using the phone; only notifications that show something do.
    func listenForOrders() {
        if protecting { UIApplication.shared.registerForRemoteNotifications() }
    }

    /// The app came to the front: report, and learn what the owner asked for meanwhile.
    @objc func checkIn() {
        guard protecting, Date().timeIntervalSince(lastReport) > 20 else { return }
        locateOnce(timeout: 6) { location in self.ping(location) }
    }

    // MARK: where the phone is

    var locationAnswer: CLAuthorizationStatus { locator.authorizationStatus }

    var mayLocate: Bool { locationAnswer == .authorizedAlways || locationAnswer == .authorizedWhenInUse }

    /// The word the web part of the app understands (see setupSteps in src/lib/native.js).
    var locationWord: String {
        switch locationAnswer {
        case .authorizedAlways: return "always"
        case .authorizedWhenInUse: return "when_in_use"
        case .notDetermined: return "not_determined"
        default: return "denied"
        }
    }

    private var backgroundLocationDeclared: Bool {
        (Bundle.main.object(forInfoDictionaryKey: "UIBackgroundModes") as? [String])?.contains("location") ?? false
    }

    /// Switches location reports on or off to match the settings.
    /// Normally: only when the iPhone has moved a few hundred metres (cheap on battery; iOS wakes the app for it).
    /// On alert: for half an hour, every few metres; then back to the cheap mode.
    func follow() {
        guard protecting, mayLocate else {
            locator.stopMonitoringSignificantLocationChanges()
            locator.stopUpdatingLocation()
            return
        }
        locator.pausesLocationUpdatesAutomatically = false
        if backgroundLocationDeclared { locator.allowsBackgroundLocationUpdates = true }
        locator.startMonitoringSignificantLocationChanges()
        if onAlert, let until = closeWatchUntil, until > Date() {
            locator.desiredAccuracy = kCLLocationAccuracyNearestTenMeters
            locator.distanceFilter = 25
            locator.startUpdatingLocation()
        } else {
            locator.stopUpdatingLocation()
        }
    }

    var following: Bool { protecting && mayLocate }

    /// Asks the owner for the location permission. `always` asks to upgrade "While using" to "Always".
    func askLocation(always: Bool, _ done: @escaping () -> Void) {
        switch locationAnswer {
        case .notDetermined:
            waitingForAnswer.append(done)
            locator.requestWhenInUseAuthorization()
        case .authorizedWhenInUse where always:
            if store.bool(forKey: Key.askedAlways) {
                // iOS shows its "Always" question once. After that nothing appears, and the app's page
                // in Settings is the only place to change it: take the owner there.
                openSettings()
                done()
            } else {
                store.set(true, forKey: Key.askedAlways)
                locator.requestAlwaysAuthorization()
                DispatchQueue.main.asyncAfter(deadline: .now() + 1.5, execute: done)
            }
        case .denied, .restricted:
            // The owner said no before, so iOS will not ask again.
            openSettings()
            done()
        default:
            done()
        }
    }

    private func openSettings() {
        if let page = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(page) }
    }

    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        let waiting = waitingForAnswer
        waitingForAnswer = []
        waiting.forEach { $0() }
        follow()
    }

    private func recentLocation() -> CLLocation? {
        guard mayLocate, let known = locator.location, Date().timeIntervalSince(known.timestamp) < 600 else { return nil }
        return known
    }

    /// One fresh position, or the last one from the past ten minutes when none arrives in time.
    func locateOnce(timeout: TimeInterval, _ done: @escaping (CLLocation?) -> Void) {
        guard mayLocate else {
            done(nil)
            return
        }
        var answered = false
        let answer: (CLLocation?) -> Void = { location in
            if answered { return }
            answered = true
            done(location)
        }
        waitingForLocation.append(answer)
        locator.requestLocation()
        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) { [weak self] in
            answer(self?.recentLocation())
        }
    }

    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard let location = locations.last else { return }
        let waiting = waitingForLocation
        waitingForLocation = []
        waiting.forEach { $0(location) }
        if let until = closeWatchUntil, until <= Date() {
            endCloseWatch()
            follow()
        }
        if protecting, Date().timeIntervalSince(lastReport) >= 30 { ping(location) }
    }

    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        let waiting = waitingForLocation
        waitingForLocation = []
        waiting.forEach { $0(nil) }
    }

    // MARK: talking to the server

    private func send(_ method: String, _ path: String, _ body: [String: Any]?, _ done: (([String: Any]?) -> Void)? = nil) {
        guard canReport, let url = URL(string: api + path) else {
            done?(nil)
            return
        }
        var request = URLRequest(url: url, timeoutInterval: 15)
        request.httpMethod = method
        if !token.isEmpty { request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization") }
        if !deviceKey.isEmpty { request.setValue(deviceKey, forHTTPHeaderField: "X-Device-Key") }
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        if let body = body {
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        }
        let time = BackgroundTime()         // lets the request finish when the app is not on screen
        URLSession.shared.dataTask(with: request) { data, response, _ in
            var answer: [String: Any]?
            if let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) {
                let parsed = data.flatMap { try? JSONSerialization.jsonObject(with: $0) }
                answer = (parsed as? [String: Any]) ?? [:]
            }
            DispatchQueue.main.async {
                done?(answer)
                time.end()
            }
        }.resume()
    }

    /// "I am here." The answer says what the phone must do now.
    func ping(_ location: CLLocation?, _ done: ((Bool) -> Void)? = nil) {
        guard configured else {
            done?(false)
            return
        }
        var body: [String: Any] = [
            "protection_ready": following,
            "app_version": Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "",
            "os": "iOS \(UIDevice.current.systemVersion)"
        ]
        if let location = location {
            body["latitude"] = location.coordinate.latitude
            body["longitude"] = location.coordinate.longitude
            if location.horizontalAccuracy >= 0 { body["accuracy"] = location.horizontalAccuracy }
        }
        let level = UIDevice.current.batteryLevel
        if level >= 0 { body["battery"] = Int((level * 100).rounded()) }
        if store.bool(forKey: Key.sirenStopPending) { body["siren_stopped"] = true }
        // Apple's current address for this iPhone, so the owner's orders keep finding it.
        if let address = store.string(forKey: Key.pushAddress), address.count >= 20 { body["push_token"] = address }
        lastReport = Date()
        send("POST", "/devices/\(deviceId)/ping", body) { answer in
            if let state = answer?["state"] as? [String: Any] { self.apply(state) }
            done?(answer != nil)
        }
    }

    /// Carries out the server's "state".
    private func apply(_ state: [String: Any]) {
        let alert = state["locked"] as? Bool ?? false
        let siren = state["siren_active"] as? Bool ?? false
        store.set(state["lost_message"] as? String ?? "", forKey: Key.lostMessage)
        store.set(state["contact_phone"] as? String ?? "", forKey: Key.contactPhone)
        let wasOnAlert = onAlert
        store.set(alert, forKey: Key.alert)
        if !siren { store.set(false, forKey: Key.sirenStopPending) }
        if alert && !wasOnAlert { beginCloseWatch() }
        if !alert { endCloseWatch() }
        if siren {
            if !sirenSounding && !store.bool(forKey: Key.sirenStopPending) { startSiren(.remote, seconds: 0) }
        } else if sirenSounding && sirenReason == .remote {
            stopSiren(tellServer: false)
        }
        follow()
    }

    /// Half an hour of exact positions. A timer ends it, because an iPhone that lies still sends no position
    /// from which the end could be noticed, and exact positioning must not stay on until the battery is empty.
    private func beginCloseWatch() {
        closeWatchUntil = Date().addingTimeInterval(30 * 60)
        closeWatchEnd?.invalidate()
        closeWatchEnd = Timer.scheduledTimer(withTimeInterval: 30 * 60, repeats: false) { [weak self] _ in
            self?.endCloseWatch()
            self?.follow()
        }
    }

    private func endCloseWatch() {
        closeWatchUntil = nil
        closeWatchEnd?.invalidate()
        closeWatchEnd = nil
    }

    // MARK: orders from the owner (push messages)

    /// `done(true)` when the message was an order for this iPhone.
    func order(_ userInfo: [AnyHashable: Any], _ done: @escaping (Bool) -> Void) {
        let orders = ["device_siren", "device_siren_stop", "device_ping"]
        guard let type = userInfo["type"] as? String, orders.contains(type), configured,
              (userInfo["device_id"] as? String) == deviceId else {
            done(false)
            return
        }
        if type == "device_siren" {
            store.set(false, forKey: Key.sirenStopPending)
            if let message = userInfo["lost_message"] as? String { store.set(message, forKey: Key.lostMessage) }
            startSiren(.remote, seconds: 0)
        } else if type == "device_siren_stop" {
            stopSiren(tellServer: false)
        }
        // Every order ends with a report: the owner sees a fresh position, and the answer carries the full state.
        locateOnce(timeout: 8) { location in
            self.ping(location) { _ in done(true) }
        }
    }

    func pushAddressChanged(_ address: Data) {
        store.set(address.map { String(format: "%02X", $0) }.joined(), forKey: Key.pushAddress)
        registerPush()
    }

    /// Orders for this protected iPhone are sent to this address only.
    func registerPush() {
        guard signedIn, let address = store.string(forKey: Key.pushAddress), !address.isEmpty else { return }
        var body: [String: Any] = ["token": address, "platform": "ios"]
        if protecting { body["device_id"] = deviceId }
        send("POST", "/push/register", body)
    }

    // MARK: the siren

    static var sirenURL: URL {
        FileManager.default.urls(for: .libraryDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("Sounds", isDirectory: true)
            .appendingPathComponent(sirenFile)
    }

    /// Makes the siren's sound file once: a wail between about 600 and 1300 Hz, 28 seconds long
    /// (iOS plays notification sounds of up to 30 seconds). It goes in Library/Sounds, where iOS looks
    /// for the sound a notification names.
    static func writeSirenFile() {
        let url = sirenURL
        if FileManager.default.fileExists(atPath: url.path) { return }
        let rate = 22050
        let count = rate * 28
        var samples = Data(capacity: count * 2)
        var phase = 0.0
        for index in 0..<count {
            let time = Double(index) / Double(rate)
            let pitch = 950.0 + 350.0 * sin(2.0 * Double.pi * 2.0 * time)
            phase += 2.0 * Double.pi * pitch / Double(rate)
            let sample = Int16(sin(phase) * 30000.0)
            samples.append(UInt8(truncatingIfNeeded: sample))
            samples.append(UInt8(truncatingIfNeeded: sample >> 8))
        }
        func bytes(_ value: Int, _ length: Int) -> Data {
            Data((0..<length).map { UInt8(truncatingIfNeeded: value >> (8 * $0)) })
        }
        var wav = Data()
        wav.append(Data("RIFF".utf8))
        wav.append(bytes(36 + samples.count, 4))
        wav.append(Data("WAVEfmt ".utf8))
        wav.append(bytes(16, 4))            // size of the format block
        wav.append(bytes(1, 2))             // plain PCM
        wav.append(bytes(1, 2))             // one channel
        wav.append(bytes(rate, 4))
        wav.append(bytes(rate * 2, 4))      // bytes per second
        wav.append(bytes(2, 2))             // bytes per sample
        wav.append(bytes(16, 2))            // bits per sample
        wav.append(Data("data".utf8))
        wav.append(bytes(samples.count, 4))
        wav.append(samples)
        try? FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? wav.write(to: url, options: .atomic)
    }

    /// - Parameter seconds: stop by itself after this many seconds (0: after half an hour).
    @discardableResult
    func startSiren(_ reason: SirenReason, seconds: Int) -> Bool {
        GlenntekPhone.writeSirenFile()
        stopPlayer()
        do {
            let session = AVAudioSession.sharedInstance()
            // "playback" is heard with the ring switch on silent. With the app in the background iOS only lets
            // a session start that mixes with other sound; if even that is refused, the notification's own
            // sound (the same file) is what the person holding the iPhone hears.
            let hidden = UIApplication.shared.applicationState == .background
            try session.setCategory(.playback, mode: .default, options: hidden ? [.mixWithOthers] : [])
            try session.setActive(true)
            let siren = try AVAudioPlayer(contentsOf: GlenntekPhone.sirenURL)
            siren.numberOfLoops = -1
            siren.volume = 1.0
            siren.prepareToPlay()
            if !siren.play() { return false }
            player = siren
        } catch {
            NSLog("Glenntek: the siren could not start here: \(error.localizedDescription)")
            return false
        }
        sirenReason = reason
        sirenLimit?.invalidate()
        sirenLimit = Timer.scheduledTimer(withTimeInterval: seconds > 0 ? TimeInterval(seconds) : 30 * 60, repeats: false) { [weak self] _ in
            self?.stopSiren(tellServer: true)
        }
        return true
    }

    private func stopPlayer() {
        sirenLimit?.invalidate()
        sirenLimit = nil
        player?.stop()
        player = nil
    }

    /// - Parameter tellServer: true when it was stopped on the iPhone itself. The server must then stop asking
    ///   for it, or the phone's next report would start it again.
    func stopSiren(tellServer: Bool) {
        let wasSounding = sirenSounding
        stopPlayer()
        try? AVAudioSession.sharedInstance().setActive(false, options: [.notifyOthersOnDeactivation])
        if !wasSounding { return }
        plugin?.notifyListeners("sirenStopped", data: [:])
        if tellServer && sirenReason == .remote && configured {
            store.set(true, forKey: Key.sirenStopPending)
            ping(recentLocation())
        }
    }

    // MARK: the charger (for the movement alarm)

    var pluggedIn: Bool {
        let state = UIDevice.current.batteryState
        return state == .charging || state == .full
    }

    @objc private func chargerChanged() {
        plugin?.notifyListeners("chargerChange", data: ["plugged": pluggedIn])
    }

    // MARK: what the web part of the app is told

    func status(_ done: @escaping ([String: Any]) -> Void) {
        UNUserNotificationCenter.current().getNotificationSettings { settings in
            let allowed = [.authorized, .provisional, .ephemeral].contains(settings.authorizationStatus)
            DispatchQueue.main.async {
                let level = UIDevice.current.batteryLevel
                done([
                    "supported": true,
                    "platform": "ios",
                    "manufacturer": "",
                    "model": UIDevice.current.model,
                    "battery": level >= 0 ? Int((level * 100).rounded()) : -1,
                    "plugged": self.pluggedIn,
                    "auth": self.signedIn,
                    "enabled": self.enabled,
                    "device_id": self.deviceId,
                    "location": self.locationWord,
                    "notifications": allowed,
                    "tracking": self.following,
                    "siren_active": self.sirenSounding,
                    "alert": self.onAlert
                ])
            }
        }
    }
}
