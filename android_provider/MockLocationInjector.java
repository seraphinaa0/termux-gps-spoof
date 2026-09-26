package com.termux.gpsmock;

import android.location.Location;
import android.location.LocationManager;
import android.location.Criteria;
import android.os.SystemClock;
import java.lang.reflect.Method;

/**
 * Standalone Java entry point executed via app_process to inject mock location
 * directly into Android's LocationManager service with root or shell privileges.
 * 
 * Usage:
 * CLASSPATH=/data/data/com.termux/files/home/MockLocation.dex app_process /system/bin com.termux.gpsmock.MockLocationInjector <lat> <lon> <alt> <speed> <bearing> <accuracy>
 */
public class MockLocationInjector {
    private static final String PROVIDER_NAME = LocationManager.GPS_PROVIDER;

    public static void main(String[] args) {
        if (args.length < 2) {
            System.err.println("Usage: MockLocationInjector <lat> <lon> [altitude] [speed] [bearing] [accuracy]");
            System.exit(1);
        }

        try {
            double lat = Double.parseDouble(args[0]);
            double lon = Double.parseDouble(args[1]);
            double alt = args.length > 2 ? Double.parseDouble(args[2]) : 15.0;
            float speed = args.length > 3 ? Float.parseFloat(args[3]) : 3.0f;
            float bearing = args.length > 4 ? Float.parseFloat(args[4]) : 0.0f;
            float accuracy = args.length > 5 ? Float.parseFloat(args[5]) : 3.0f;

            // Get LocationManager via reflection or ServiceManager
            Class<?> smClass = Class.forName("android.os.ServiceManager");
            Method getService = smClass.getMethod("getService", String.class);
            Object binder = getService.invoke(null, "location");

            if (binder == null) {
                System.err.println("Failed to obtain location service binder.");
                System.exit(1);
            }

            Class<?> stubClass = Class.forName("android.location.ILocationManager$Stub");
            Method asInterface = stubClass.getMethod("asInterface", android.os.IBinder.class);
            Object locManager = asInterface.invoke(null, binder);

            // Construct Location object
            Location mockLoc = new Location(PROVIDER_NAME);
            mockLoc.setLatitude(lat);
            mockLoc.setLongitude(lon);
            mockLoc.setAltitude(alt);
            mockLoc.setSpeed(speed);
            mockLoc.setBearing(bearing);
            mockLoc.setAccuracy(accuracy);
            mockLoc.setTime(System.currentTimeMillis());
            mockLoc.setElapsedRealtimeNanos(SystemClock.elapsedRealtimeNanos());

            // Try to set test provider location
            try {
                Method setLocMethod = locManager.getClass().getMethod(
                    "setTestProviderLocation", String.class, Location.class, String.class
                );
                setLocMethod.invoke(locManager, PROVIDER_NAME, mockLoc, "com.termux.gpsmock");
            } catch (NoSuchMethodException e) {
                // Older Android signature without opPackageName
                Method setLocMethod = locManager.getClass().getMethod(
                    "setTestProviderLocation", String.class, Location.class
                );
                setLocMethod.invoke(locManager, PROVIDER_NAME, mockLoc);
            }

            System.out.println("Mock location injected successfully: " + lat + ", " + lon);

        } catch (Exception e) {
            System.err.println("Injection error: " + e.getMessage());
            e.printStackTrace();
            System.exit(2);
        }
    }
}
