Java.perform(function() {
    console.log("=================================================");
    console.log("🏃 HUST iCTSV IN-MEMORY SENSOR & GPS SPOOFER READY");
    console.log("=================================================");

    var SensorManager = Java.use("android.hardware.SensorManager");
    var SensorEvent = Java.use("android.hardware.SensorEvent");
    var LocationManager = Java.use("android.location.LocationManager");
    var Location = Java.use("android.location.Location");
    var SystemClock = Java.use("android.os.SystemClock");

    var stepListeners = [];
    var locListeners = [];
    var currentSteps = 0;

    // Route coordinates: San Van Dong Bach Khoa (61 waypoints)
    var routePoints = [
        [21.00421, 105.84518], [21.00465, 105.84517], [21.00508, 105.84524],
        [21.00531, 105.84545], [21.00532, 105.84572], [21.00511, 105.84594],
        [21.00468, 105.84601], [21.00424, 105.84599], [21.00401, 105.84578],
        [21.00400, 105.84542], [21.00421, 105.84518], [21.00465, 105.84517],
        [21.00508, 105.84524], [21.00531, 105.84545], [21.00532, 105.84572],
        [21.00511, 105.84594], [21.00468, 105.84601], [21.00424, 105.84599],
        [21.00401, 105.84578], [21.00400, 105.84542], [21.00421, 105.84518],
        [21.00465, 105.84517], [21.00508, 105.84524], [21.00531, 105.84545],
        [21.00532, 105.84572], [21.00511, 105.84594], [21.00468, 105.84601],
        [21.00424, 105.84599], [21.00401, 105.84578], [21.00400, 105.84542],
        [21.00421, 105.84518], [21.00465, 105.84517], [21.00508, 105.84524],
        [21.00531, 105.84545], [21.00532, 105.84572], [21.00511, 105.84594],
        [21.00468, 105.84601], [21.00424, 105.84599], [21.00401, 105.84578],
        [21.00400, 105.84542], [21.00421, 105.84518], [21.00465, 105.84517],
        [21.00508, 105.84524], [21.00531, 105.84545], [21.00532, 105.84572],
        [21.00511, 105.84594], [21.00468, 105.84601], [21.00424, 105.84599],
        [21.00401, 105.84578], [21.00400, 105.84542], [21.00421, 105.84518],
        [21.00465, 105.84517], [21.00508, 105.84524], [21.00531, 105.84545],
        [21.00532, 105.84572], [21.00511, 105.84594], [21.00468, 105.84601],
        [21.00424, 105.84599], [21.00401, 105.84578], [21.00400, 105.84542],
        [21.00421, 105.84518]
    ];
    var routeIdx = 0;

    // 1. Hook SensorManager: provide fake TYPE_STEP_COUNTER (19) and TYPE_STEP_DETECTOR (18)
    SensorManager.getDefaultSensor.overload('int').implementation = function(type) {
        if (type === 19 || type === 18) {
            console.log("[Sensor] App requested step counter! Providing virtual sensor.");
            return this.getDefaultSensor(1); // Return accelerometer as handle
        }
        return this.getDefaultSensor(type);
    };

    SensorManager.registerListener.overload('android.hardware.SensorEventListener', 'android.hardware.Sensor', 'int').implementation = function(listener, sensor, delay) {
        console.log("[Sensor] Registered step listener: " + listener.$className);
        stepListeners.push(listener);
        return this.registerListener(listener, sensor, delay);
    };

    // 2. Hook LocationManager: intercept LocationListener for GPS
    var overloads = LocationManager.requestLocationUpdates.overloads;
    for (var i = 0; i < overloads.length; i++) {
        overloads[i].implementation = function() {
            for (var a = 0; a < arguments.length; a++) {
                var arg = arguments[a];
                if (arg && arg.onLocationChanged) {
                    console.log("[GPS] Intercepted LocationListener: " + arg.$className);
                    locListeners.push(arg);
                }
            }
            return this.requestLocationUpdates.apply(this, arguments);
        };
    }

    // 3. Obtain SensorEvent constructor via reflection
    var SensorEventCtor = null;
    try {
        var ctors = SensorEvent.class.getDeclaredConstructors();
        for (var c = 0; c < ctors.length; c++) {
            ctors[c].setAccessible(true);
            SensorEventCtor = ctors[c];
            break;
        }
    } catch(e) {
        console.log("[-] SensorEvent constructor error: " + e);
    }

    // 4. Background Step Tick Loop (150 steps/min = ~1 step every 400ms)
    setInterval(function() {
        if (stepListeners.length === 0 || !SensorEventCtor) return;
        currentSteps += 1;

        Java.perform(function() {
            try {
                var ev = SensorEventCtor.newInstance([Java.array('float', [currentSteps, 0.0, 0.0])]);
                ev.timestamp.value = SystemClock.elapsedRealtimeNanos();
                for (var s = 0; s < stepListeners.length; s++) {
                    stepListeners[s].onSensorChanged(ev);
                }
                if (currentSteps % 10 === 0) {
                    console.log("[iCTSV] 👟 Bước chân: " + currentSteps);
                }
            } catch(err) {
                // ignore
            }
        });
    }, 400);

    // 5. Background GPS Tick Loop (every 1.5 seconds)
    setInterval(function() {
        if (locListeners.length === 0) return;
        
        var pt = routePoints[routeIdx];
        routeIdx = (routeIdx + 1) % routePoints.length;

        Java.perform(function() {
            try {
                var loc = Location.$new("gps");
                loc.setLatitude(pt[0]);
                loc.setLongitude(pt[1]);
                loc.setSpeed(2.56); // 9.2 km/h (Pace ~06:30 min/km)
                loc.setBearing(45.0);
                loc.setAccuracy(2.0);
                loc.setTime(Date.now());
                loc.setElapsedRealtimeNanos(SystemClock.elapsedRealtimeNanos());

                for (var l = 0; l < locListeners.length; l++) {
                    locListeners[l].onLocationChanged(loc);
                }
                console.log("[iCTSV] 📍 GPS: Lat " + pt[0].toFixed(5) + ", Lon " + pt[1].toFixed(5) + " (Pace 06:30)");
            } catch(err) {
                // ignore
            }
        });
    }, 1500);

    console.log("[*] Ready! Mở màn hình Chạy bộ trên app iCTSV để bắt đầu.");
});
