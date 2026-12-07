-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile

# sherpa-onnx resolves these classes from native code by name.
-keep class com.k2fsa.sherpa.onnx.** { *; }
