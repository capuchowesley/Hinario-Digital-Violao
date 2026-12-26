import java.util.Properties

plugins {
    id("com.android.application")
}

// Assinatura de release: crie "keystore.properties" na raiz (veja LEIA-ME-APK.md).
// Sem ele, o APK de release é assinado com a chave de debug (instala normalmente no celular).
val keystoreProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    namespace = "br.com.hinario.violao"
    compileSdk = 36

    defaultConfig {
        applicationId = "br.com.hinario.violao"
        minSdk = 29
        targetSdk = 36
        // O Google Play exige versionCode maior a cada envio. O GitHub Actions passa -PversionCode=<nº da execução>.
        versionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull() ?: 1
        versionName = (project.findProperty("versionName") as String?) ?: "1.0"
    }

    signingConfigs {
        if (keystoreProps.containsKey("storeFile")) {
            create("release") {
                storeFile = rootProject.file(keystoreProps.getProperty("storeFile"))
                storePassword = keystoreProps.getProperty("storePassword")
                keyAlias = keystoreProps.getProperty("keyAlias")
                keyPassword = keystoreProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = if (keystoreProps.containsKey("storeFile"))
                signingConfigs.getByName("release") else signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    androidResources {
        // JSON dos hinos são comprimidos pelo APK; o resto segue o padrão
        noCompress += listOf("mp4")
    }

    packaging {
        resources.excludes += listOf("META-INF/*.version", "DebugProbesKt.bin", "kotlin-tooling-metadata.json")
    }
}

dependencies {
    implementation("androidx.webkit:webkit:1.11.0")
    implementation("com.android.billingclient:billing:8.0.0")
}
