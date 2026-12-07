import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

// 签名凭据只从本机 local.properties 或环境变量读取，避免随仓库公开。
val localProperties = Properties().apply {
    val propsFile = rootProject.file("local.properties")
    if (propsFile.exists()) propsFile.inputStream().use { load(it) }
}

fun credential(key: String, env: String): String =
    localProperties.getProperty(key) ?: System.getenv(env) ?: ""

android {
    namespace = "com.hepietou.kataid"
    compileSdk = 37
    compileSdkMinor = 1

    defaultConfig {
        applicationId = "com.hepietou.kataid"
        minSdk = 26
        targetSdk = 37
        versionCode = 4
        versionName = "0.4.0"
        ndk {
            abiFilters += "arm64-v8a"
        }
    }

    signingConfigs {
        create("release") {
            storeFile = file("../keystore/kataid.jks")
            storePassword = credential("kataid.storePassword", "KATAID_STORE_PASSWORD")
            keyAlias = credential("kataid.keyAlias", "KATAID_KEY_ALIAS")
            keyPassword = credential("kataid.keyPassword", "KATAID_KEY_PASSWORD")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            signingConfig = signingConfigs.getByName("release")
        }
        debug {
            applicationIdSuffix = ".debug"
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
    }

    packaging {
        resources.excludes += setOf("/META-INF/{AL2.0,LGPL2.1}")
    }

    androidResources {
        // sherpa-onnx reads the model and tokens through AAsset_getBuffer, which
        // returns null for deflated entries, so both must stay stored. The
        // espeak-ng data is copied out of the assets by Speaker, so it may stay
        // compressed.
        noCompress += setOf("onnx", "txt")
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.12.00"))
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material3:material3")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.11.0")
    implementation(files("libs/sherpa-onnx.aar"))
}
