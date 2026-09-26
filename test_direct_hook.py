import frida
import time
import sys

js_code = """
Java.perform(function() {
    console.log("[*] Injected into iCTSV!");

    var SensorManager = Java.use("android.hardware.SensorManager");
    var LocationManager = Java.use("android.location.LocationManager");
    var Location = Java.use("android.location.Location");
    var SensorEvent = Java.use("android.hardware.SensorEvent");
    var SystemClock = Java.use("android.os.SystemClock");

    var stepListeners = [];
    var locListeners = [];

    // --- 1. Hook SensorManager for Step Counter ---
    SensorManager.getDefaultSensor.overload('int').implementation = function(type) {
        send("[Sensor] getDefaultSensor called for type: " + type);
        if (type === 19 || type === 18) {
            send("[Sensor] >>> Emulating Sensor.TYPE_STEP_COUNTER!");
            return this.getDefaultSensor(1); // Return accelerometer as handle
        }
        return this.getDefaultSensor(type);
    };

    SensorManager.registerListener.overload('android.hardware.SensorEventListener', 'android.hardware.Sensor', 'int').implementation = function(l, s, d) {
        send("[Sensor] registerListener: " + l.$className + " for sensor type: " + s.getType());
        stepListeners.push(l);
        return this.registerListener(l, s, d);
    };

    // --- 2. Hook LocationManager for GPS ---
    var overloads = LocationManager.requestLocationUpdates.overloads;
    for (var i = 0; i < overloads.length; i++) {
        overloads[i].implementation = function() {
            for (var a = 0; a < arguments.length; a++) {
                if (arguments[a] && arguments[a].$className && arguments[a].onLocationChanged) {
                    send("[GPS] Intercepted LocationListener: " + arguments[a].$className);
                    locListeners.push(arguments[a]);
                }
            }
            return this.requestLocationUpdates.apply(this, arguments);
        };
    }

    send("[*] All hooks installed successfully!");

    // Export RPC functions to Python
    rpc.exports = {
        injectStep: function(steps) {
            if (stepListeners.length === 0) {
                return false;
            }
            try {
                // Find SensorEvent constructor
                var ctors = SensorEvent.class.getDeclaredConstructors();
                ctors[0].setAccessible(true);
                var ev = ctors[0].newInstance([Java.array('float', [steps, 0.0, 0.0])]);
                ev.timestamp.value = SystemClock.elapsedRealtimeNanos();
                
                for (var i = 0; i < stepListeners.length; i++) {
                    try {
                        stepListeners[i].onSensorChanged(ev);
                    } catch(e) {}
                }
                return true;
            } catch(e) {
                send("[-] Step inject error: " + e);
                return false;
            }
        },
        injectLocation: function(lat, lon, speed, bearing) {
            if (locListeners.length === 0) {
                return false;
            }
            try {
                var loc = Location.$new("gps");
                loc.setLatitude(lat);
                loc.setLongitude(lon);
                loc.setSpeed(speed);
                loc.setBearing(bearing);
                loc.setAccuracy(2.5);
                loc.setTime(Date.now());
                loc.setElapsedRealtimeNanos(SystemClock.elapsedRealtimeNanos());

                for (var i = 0; i < locListeners.length; i++) {
                    try {
                        locListeners[i].onLocationChanged(loc);
                    } catch(e) {}
                }
                return true;
            } catch(e) {
                send("[-] Location inject error: " + e);
                return false;
            }
        }
    };
});
"""

def main():
    print("[*] Connecting to LDPlayer via Frida...")
    dev = frida.get_usb_device()
    session = dev.attach('ictsv')
    script = session.create_script(js_code)

    def on_message(message, data):
        if message['type'] == 'send':
            print(f"[Frida] {message['payload']}")
        elif message['type'] == 'error':
            print(f"[Frida Error] {message['description']}")

    script.on('message', on_message)
    script.load()
    print("[*] Hook is active! Waiting 5s...")
    time.sleep(5)
    session.detach()

if __name__ == "__main__":
    main()
