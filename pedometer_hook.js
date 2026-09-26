Java.perform(function() {
    console.log("=================================================");
    console.log("🏃 HUST iCTSV FLUTTER PEDOMETER SPOOFER (UI THREAD)");
    console.log("=================================================");

    var Integer = Java.use("java.lang.Integer");
    var StringCls = Java.use("java.lang.String");
    var SensorManager = Java.use("android.hardware.SensorManager");
    var Handler = Java.use("android.os.Handler");
    var Looper = Java.use("android.os.Looper");
    var mainHandler = Handler.$new(Looper.getMainLooper());
    var y0_c = Java.use("y0.c");

    var stepSink = null;
    var statusSink = null;
    var currentSteps = 0;
    var timerId = null;

    // Safety: SensorManager hook
    try {
        SensorManager.getDefaultSensor.overload('int').implementation = function(type) {
            if (type === 19 || type === 18) {
                console.log("[Sensor] Mocking sensor type " + type);
                return this.getDefaultSensor(1);
            }
            return this.getDefaultSensor(type);
        };
    } catch(e) {}

    // Hook y0.c (StreamHandler)
    y0_c.c.implementation = function(args, events) {
        var channelName = this.s.value ? this.s.value.toString() : "unknown";
        console.log("[Pedometer Hook] >>> onListen called for channel: " + channelName);

        if (channelName === "StepCount") {
            stepSink = Java.retain(events);
            Java.scheduleOnMainThread(function() {
                try {
                    stepSink.a(Integer.valueOf(currentSteps));
                    console.log("[Pedometer Hook] Connected StepCount sink on UI thread! Current steps: " + currentSteps);
                } catch(e) {
                    console.log("[-] StepCount init error: " + e);
                }
            });
        } else if (channelName === "StepDetection") {
            statusSink = Java.retain(events);
            Java.scheduleOnMainThread(function() {
                try {
                    statusSink.a(StringCls.$new("walking"));
                    console.log("[Pedometer Hook] Connected StepDetection sink on UI thread! Status: walking");
                } catch(e) {
                    console.log("[-] StepDetection init error: " + e);
                }
            });
        }

        // Start step ticker if not running
        if (!timerId) {
            timerId = setInterval(function() {
                currentSteps += 1;

                Java.scheduleOnMainThread(function() {
                    try {
                        if (statusSink) {
                            statusSink.a(StringCls.$new("walking"));
                        }
                        if (stepSink) {
                            stepSink.a(Integer.valueOf(currentSteps));
                            if (currentSteps % 5 === 0) {
                                console.log("[SPOOFER] 👟 Bước chân (UI Thread): " + currentSteps);
                            }
                        }
                    } catch(err) {
                        console.log("[-] MainThread ticker error: " + err);
                    }
                });
            }, 400); // ~150 steps/min
        }
    };

    y0_c.a.implementation = function(args) {
        var channelName = this.s.value ? this.s.value.toString() : "unknown";
        console.log("[Pedometer Hook] >>> onCancel called for channel: " + channelName);
        if (channelName === "StepCount") stepSink = null;
        if (channelName === "StepDetection") statusSink = null;
        if (!stepSink && !statusSink && timerId) {
            clearInterval(timerId);
            timerId = null;
        }
        this.a(args);
    };

    console.log("[*] Complete Pedometer spoofer with Java.scheduleOnMainThread ready!");
});
