import frida
import time
import sys

js_code = """
Java.perform(function() {
    console.log("[*] Initializing Virtual Step Counter for iCTSV...");

    var SensorManager = Java.use("android.hardware.SensorManager");
    var SystemSensorManager = Java.use("android.hardware.SystemSensorManager");
    var Sensor = Java.use("android.hardware.Sensor");
    var SensorEvent = Java.use("android.hardware.SensorEvent");

    var activeListeners = [];
    var currentSteps = 100;

    // 1. Hook getDefaultSensor(int)
    SensorManager.getDefaultSensor.overload('int').implementation = function(type) {
        console.log("[SensorManager] App requested sensor type: " + type);
        if (type === 19 || type === 18) { // TYPE_STEP_COUNTER (19) or TYPE_STEP_DETECTOR (18)
            console.log("[SensorManager] >>> Intercepted! Emulating TYPE_STEP_COUNTER!");
            // Return accelerometer as the underlying sensor handle
            var fakeSensor = this.getDefaultSensor(1); // TYPE_ACCELEROMETER
            return fakeSensor;
        }
        return this.getDefaultSensor(type);
    };

    // 2. Hook registerListener in SensorManager
    SensorManager.registerListener.overload('android.hardware.SensorEventListener', 'android.hardware.Sensor', 'int').implementation = function(listener, sensor, delay) {
        var sType = sensor.getType();
        console.log("[SensorManager] registerListener called for sensor type: " + sType);
        
        // Save the listener
        activeListeners.push(listener);
        console.log("[SensorManager] Registered listener: " + listener.$className);
        
        return this.registerListener(listener, sensor, delay);
    };

    // 3. Background step generator in JavaScript
    var SensorEventCtor = null;
    try {
        var ctors = SensorEvent.class.getDeclaredConstructors();
        for (var i = 0; i < ctors.length; i++) {
            ctors[i].setAccessible(true);
            SensorEventCtor = ctors[i];
            break;
        }
        console.log("[*] Found SensorEvent constructor: " + SensorEventCtor);
    } catch(e) {
        console.log("[-] Error finding SensorEvent ctor: " + e);
    }

    var SystemClock = Java.use("android.os.SystemClock");

    setInterval(function() {
        if (activeListeners.length === 0) return;
        currentSteps += 2; // +2 steps every interval

        Java.perform(function() {
            try {
                // Create SensorEvent
                var event = SensorEventCtor.newInstance([Java.array('float', [currentSteps, 0.0, 0.0])]);
                event.timestamp.value = SystemClock.elapsedRealtimeNanos();
                
                for (var i = 0; i < activeListeners.length; i++) {
                    try {
                        activeListeners[i].onSensorChanged(event);
                    } catch(err) {
                        // ignore
                    }
                }
                console.log("[VirtualStep] Dispatched step count: " + currentSteps);
            } catch(e) {
                console.log("[-] Dispatch error: " + e);
            }
        });
    }, 800); // every 800ms (~150 steps/min)

    console.log("[*] Virtual Step Counter hook active!");
});
"""

def main():
    print("[*] Connecting to LDPlayer...")
    device = frida.get_device_matching(lambda d: '127.0.0.1' in d.id)
    print(f"[*] Attaching to iCTSV on {device.id}...")
    session = device.attach('ictsv')
    script = session.create_script(js_code)
    
    def on_message(message, data):
        if message['type'] == 'send':
            print(f"[Frida] {message['payload']}")
        elif message['type'] == 'error':
            print(f"[Frida Error] {message['description']}")
            if 'stack' in message:
                print(message['stack'])

    script.on('message', on_message)
    script.load()
    print("[*] Hook successfully installed! Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        session.detach()
        print("\n[*] Detached.")

if __name__ == "__main__":
    main()
