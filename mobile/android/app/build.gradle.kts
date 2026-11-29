import java.util.Properties

plugins {
    id("com.android.application")
    id("dev.flutter.flutter-gradle-plugin")
}

val keys = Properties()
val keysFile = rootProject.file("key.properties")
if (keysFile.exists()) keysFile.inputStream().use { keys.load(it) }

android {
    namespace = "edu.records.student_records"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    defaultConfig {
        applicationId = "edu.records.student_records"
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
        manifestPlaceholders["cleartextAllowed"] = "false"
    }
    signingConfigs {
        if (keysFile.exists()) create("production") {
            keyAlias = keys.getProperty("keyAlias")
            keyPassword = keys.getProperty("keyPassword")
            storeFile = rootProject.file(keys.getProperty("storeFile"))
            storePassword = keys.getProperty("storePassword")
        }
    }
    flavorDimensions += "environment"
    productFlavors {
        create("demo") {
            dimension = "environment"
            applicationIdSuffix = ".demo"
            manifestPlaceholders["cleartextAllowed"] = "true"
        }
        create("production") {
            dimension = "environment"
        }
    }
    buildTypes {
        getByName("debug") {
            manifestPlaceholders["cleartextAllowed"] = "true"
        }
        release {
            productFlavors.getByName("demo").signingConfig = signingConfigs.getByName("debug")
            if (keysFile.exists()) {
                productFlavors.getByName("production").signingConfig = signingConfigs.getByName("production")
            }
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
