#!/bin/sh
# Linux, JDK 17. Run with sh from any directory.
set -eu
cd "$(dirname "$0")"
: "${JAVA_HOME:?Set JAVA_HOME to the JDK}"
: "${ORHOME:?Set ORHOME to the installed ADB runtime}"
mkdir -p build
classes=$(mktemp -d "$PWD/build/classes.XXXXXX")
trap 'rm -rf "$classes"' EXIT
"$JAVA_HOME/bin/javac" --release 17 -d "$classes" src/main/java/com/avainformatics/ava/jdbc/*.java
"$JAVA_HOME/bin/jar" --create --file build/ava-jdbc.jar -C "$classes" . -C src/main/resources META-INF
c++ -std=c++17 -fPIC -shared -I"$JAVA_HOME/include" -I"$JAVA_HOME/include/linux" \
  -I../../native/include src/main/cpp/ava_jdbc_jni.cpp -L"$ORHOME/lib" -lava -o build/libavajdbc.so
if [ "${1:-}" = "--test" ]; then
  "$JAVA_HOME/bin/javac" -cp build/ava-jdbc.jar -d "$classes" src/test/java/AvaJdbcTest.java
  "$JAVA_HOME/bin/java" -Djava.library.path="$PWD/build" -cp "build/ava-jdbc.jar:$classes" AvaJdbcTest
fi
