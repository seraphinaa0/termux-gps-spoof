#!/bin/bash
# Script to compile MockLocationInjector.java into MockLocation.dex on Termux or Linux
# Requires: ecj (or javac) and d8 (or dx)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "[*] Checking compilers..."

# Check for android.jar
ANDROID_JAR=""
if [ -f "/system/framework/framework.jar" ]; then
    ANDROID_JAR="/system/framework/framework.jar"
elif [ -n "$ANDROID_HOME" ] && [ -f "$ANDROID_HOME/platforms/android-34/android.jar" ]; then
    ANDROID_JAR="$ANDROID_HOME/platforms/android-34/android.jar"
fi

mkdir -p bin

echo "[*] Compiling MockLocationInjector.java..."
if command -v ecj >/dev/null 2>&1; then
    ecj -cp "$ANDROID_JAR" -d bin MockLocationInjector.java
elif command -v javac >/dev/null 2>&1; then
    javac -cp "$ANDROID_JAR" -d bin MockLocationInjector.java
else
    echo "[-] Neither ecj nor javac found. Install with: pkg install ecj"
    exit 1
fi

echo "[*] Converting class to DEX..."
if command -v d8 >/dev/null 2>&1; then
    d8 --output . bin/com/termux/gpsmock/MockLocationInjector.class
    mv classes.dex MockLocation.dex
elif command -v dx >/dev/null 2>&1; then
    dx --dex --output=MockLocation.dex bin
else
    echo "[-] Neither d8 nor dx found. Install android-tools or build-tools."
    exit 1
fi

echo "[+] Successfully built MockLocation.dex!"
