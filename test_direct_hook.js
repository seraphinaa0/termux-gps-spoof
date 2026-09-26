Java.perform(function() {
    console.log("[*] Injected into iCTSV via Frida CLI!");
    console.log("Java available: " + Java.available);

    var SensorManager = Java.use("android.hardware.SensorManager");
    console.log("[*] SensorManager class loaded: " + SensorManager);
});
