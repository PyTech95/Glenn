// Glenntek on iPhone, part 2 of 2: the window, and the bridge between the web part of the app and the phone.
// (Part 1 is AppDelegate.swift, which also explains why there are only two files.)
import UIKit
import Capacitor
import UserNotifications

class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options connectionOptions: UIScene.ConnectionOptions) {
        guard let windowScene = scene as? UIWindowScene else { return }

        window = UIWindow(windowScene: windowScene)
        window?.rootViewController = MainViewController()
        window?.makeKeyAndVisible()

        SceneDelegateProxy.shared.scene(scene, willConnectTo: session, options: connectionOptions)
    }

    func scene(_ scene: UIScene, openURLContexts URLContexts: Set<UIOpenURLContext>) {
        SceneDelegateProxy.shared.scene(scene, openURLContexts: URLContexts)
    }

    func scene(_ scene: UIScene, continue userActivity: NSUserActivity) {
        SceneDelegateProxy.shared.scene(scene, continue: userActivity)
    }
}

/// The app's only screen: the web part of the app, with the Glenntek bridge added to it.
class MainViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(GlenntekNativePlugin())
    }
}

/// What src/lib/native.js calls. Each function has the same name as on Android (GlenntekNativePlugin.java);
/// the functions that only exist on Android are simply absent here, and native.js does not call them on iPhone.
/// scripts/check-native.cjs checks that the names match.
@objc(GlenntekNativePlugin)
public class GlenntekNativePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "GlenntekNativePlugin"
    public let jsName = "GlenntekNative"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "getStatus", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "getDeviceInfo", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "setAuth", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "setConfig", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "clear", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "askPermissions", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "requestBackgroundLocation", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "requestNotifications", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openAppSettings", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "pingNow", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "keepAwake", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "startSiren", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "stopSiren", returnType: CAPPluginReturnPromise)
    ]

    private var phone: GlenntekPhone { GlenntekPhone.shared }

    override public func load() {
        GlenntekPhone.shared.plugin = self
    }

    /// Runs on the main thread, where GlenntekPhone lives.
    private func onMain(_ work: @escaping () -> Void) {
        DispatchQueue.main.async(execute: work)
    }

    private func answerWithStatus(_ call: CAPPluginCall) {
        phone.status { call.resolve($0) }
    }

    @objc func getStatus(_ call: CAPPluginCall) {
        onMain { self.answerWithStatus(call) }
    }

    @objc func getDeviceInfo(_ call: CAPPluginCall) {
        onMain { self.answerWithStatus(call) }
    }

    /// {api, token}: where the phone reports and as which account.
    @objc func setAuth(_ call: CAPPluginCall) {
        let api = call.getString("api", "")
        let token = call.getString("token", "")
        onMain {
            self.phone.remember(api: api, token: token)
            self.phone.registerPush()
            self.phone.follow()
            call.resolve()
        }
    }

    /// {device_id, device_key, enabled, lost_message, contact_phone, lang}; only what is given changes.
    /// device_key comes once, when the iPhone is protected (see GlenntekPhone.deviceKey).
    /// (threshold and the siren settings are for Android, where wrong unlock attempts can be seen.)
    @objc func setConfig(_ call: CAPPluginCall) {
        let deviceId = call.getString("device_id")
        let deviceKey = call.getString("device_key")
        let enabled = call.getBool("enabled")
        let lostMessage = call.getString("lost_message")
        let contactPhone = call.getString("contact_phone")
        let lang = call.getString("lang")
        onMain {
            self.phone.remember(deviceId: deviceId, deviceKey: deviceKey, enabled: enabled, lostMessage: lostMessage, contactPhone: contactPhone, lang: lang)
            self.phone.follow()
            self.phone.listenForOrders()
            self.phone.registerPush()
            self.answerWithStatus(call)
        }
    }

    @objc func clear(_ call: CAPPluginCall) {
        onMain {
            self.phone.forget()
            call.resolve()
        }
    }

    /// The location question ("While using the app").
    @objc func askPermissions(_ call: CAPPluginCall) {
        onMain {
            self.phone.askLocation(always: false) {
                self.phone.follow()
                self.answerWithStatus(call)
            }
        }
    }

    /// The second location question ("Always"), which lets the iPhone report with the app closed.
    @objc func requestBackgroundLocation(_ call: CAPPluginCall) {
        onMain {
            self.phone.askLocation(always: true) {
                self.phone.follow()
                self.answerWithStatus(call)
            }
        }
    }

    @objc func requestNotifications(_ call: CAPPluginCall) {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { _, _ in
            self.onMain {
                UIApplication.shared.registerForRemoteNotifications()
                self.answerWithStatus(call)
            }
        }
    }

    @objc func openAppSettings(_ call: CAPPluginCall) {
        onMain {
            if let page = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(page) }
            call.resolve()
        }
    }

    @objc func pingNow(_ call: CAPPluginCall) {
        onMain {
            self.phone.locateOnce(timeout: 8) { location in
                self.phone.ping(location) { sent in call.resolve(["ok": sent]) }
            }
        }
    }

    /// {on}: keeps the screen on while the movement alarm is armed.
    @objc func keepAwake(_ call: CAPPluginCall) {
        let on = call.getBool("on", false)
        onMain {
            UIApplication.shared.isIdleTimerDisabled = on
            call.resolve()
        }
    }

    /// {stoppable, seconds}: stoppable false is the movement alarm, seconds above zero is "hear the siren".
    @objc func startSiren(_ call: CAPPluginCall) {
        let seconds = max(0, min(1800, call.getInt("seconds", 0)))
        let stoppable = call.getBool("stoppable", true)
        onMain {
            let reason: GlenntekPhone.SirenReason = seconds > 0 ? .test : (stoppable ? .remote : .alarm)
            call.resolve(["ok": self.phone.startSiren(reason, seconds: seconds)])
        }
    }

    @objc func stopSiren(_ call: CAPPluginCall) {
        onMain {
            self.phone.stopSiren(tellServer: true)
            call.resolve(["ok": true])
        }
    }
}
