import frida
import time

def on_message(message, data):
    print("[Frida]", message)

js_code = """
Java.perform(function() {
    send("Injected into iCTSV!");

    try {
        var SensorManager = Java.use("android.hardware.SensorManager");
        SensorManager.getDefaultSensor.overload('int').implementation = function(type) {
            send("getDefaultSensor called with type: " + type);
            var res = this.getDefaultSensor(type);
            if (res == null && type == 19) {
                send("Spoofing TYPE_STEP_COUNTER!");
                return this.getDefaultSensor(1);
            }
            return res;
        };
    } catch(e) {
        send("Error: " + e);
    }
});
"""

device = frida.get_device_matching(lambda d: d.type == 'usb' or '127.0.0.1' in d.id)
session = device.attach('ictsv')
script = session.create_script(js_code)
script.on('message', on_message)
script.load()
time.sleep(3)
session.detach()
