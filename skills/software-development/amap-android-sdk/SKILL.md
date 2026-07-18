---
name: amap-android-sdk
description: 集成高德地图 Android SDK（定位/地图/搜索）到 Android 项目 — 安全码生成、项目脚手架、调试证书SHA1提取、代码集成
category: software-development
triggers:
  - "接入高德地图"
  - "Amap Android SDK"
  - "高德定位"
  - "安卓集成高德API"
  - "安全码 SHA1 Package"
  - "配置高德 Android Key"
---

# 高德地图 Android SDK 集成

## 工作流

### 1. 获取包名 (Package Name)

通过 ADB 从已连接的 Android 设备获取目标应用的包名：

```bash
# 列出所有包，grep 过滤目标应用名
adb shell pm list packages | grep -i "<应用名>"

# 获取应用详细信息
adb shell dumpsys package <package.name> | head -40

# 常见版本信息字段
adb shell dumpsys package <package.name> | grep -E "versionName|versionCode|minSdk|targetSdk"
```

### 2. 生成/获取调试证书 SHA1

如果没有 `debug.keystore`，先生成：

```bash
# Windows (通过 winget 安装 OpenJDK)
winget install -e --id Microsoft.OpenJDK.17 --accept-package-agreements --accept-source-agreements

# 生成 debug.keystore
keytool -genkey -v -keystore ~/.android/debug.keystore \
  -alias androiddebugkey -keyalg RSA -keysize 2048 \
  -validity 10000 -storepass android -keypass android \
  -dname "CN=Android Debug,O=Android,C=US"
```

提取 SHA1 指纹：

```bash
keytool -list -v -keystore ~/.android/debug.keystore \
  -alias androiddebugkey -storepass android -keypass android \
  | grep "SHA1"
```

> **坑**: Windows 下 keytool 输出可能是 GBK 编码中文，SHA1 行格式仍为 `SHA1: XX:XX:XX:...` 可直接提取。

### 3. 合成安全码

高德控制台要求的安全码格式：

```
<SHA1>;<PackageName>
```

示例：`97:F3:98:8F:91:5D:5D:AF:C9:45:39:5C:61:E8:94:80:99:D5:51:25;com.psyche.kelivo`

### 4. 创建 Android 项目脚手架

如果本地没有 Android Studio，可以手动创建项目：

```
<project>/
├── build.gradle.kts            # 根构建文件
├── settings.gradle.kts         # 含高德 Maven 仓库
├── gradle.properties
├── gradlew / gradlew.bat       # Gradle Wrapper
├── gradle/wrapper/
│   ├── gradle-wrapper.jar
│   └── gradle-wrapper.properties
└── app/
    ├── build.gradle.kts        # 含高德 SDK 依赖
    ├── proguard-rules.pro
    └── src/main/
        ├── AndroidManifest.xml  # 定位权限 + API Key meta-data
        ├── java/com/<domain>/<app>/
        │   └── MainActivity.java
        └── res/
            ├── drawable/
            ├── layout/
            └── values/
```

#### Gradle Wrapper 设置

```bash
# 下载 Gradle 发行版
curl -sL "https://services.gradle.org/distributions/gradle-8.9-bin.zip" -o gradle-8.9-bin.zip
unzip -q gradle-8.9-bin.zip
./gradle-8.9/bin/gradle wrapper --gradle-version 8.9

# 或者直接下载 wrapper.jar（当 gradle wrapper 任务因无 Android SDK 失败时）
curl -sL "https://repo1.maven.org/maven2/org/gradle/gradle-wrapper/8.9/gradle-wrapper-8.9.jar" \
  -o gradle/wrapper/gradle-wrapper.jar
```

#### settings.gradle.kts 关键配置

```kotlin
dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
        maven("https://developer.huawei.com/repo/")
    }
}
```

### 5. 集成高德定位 SDK

#### app/build.gradle.kts

```kotlin
android {
    namespace = "com.psyche.kelivo"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.psyche.kelivo"
        minSdk = 24
        targetSdk = 36
        buildConfigField("String", "AMAP_API_KEY", "\"你的高德APIKey\"")
    }

    buildFeatures {
        buildConfig = true
    }
}

dependencies {
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("com.google.android.material:material:1.12.0")
    implementation("androidx.constraintlayout:constraintlayout:2.2.1")

    // 高德定位 SDK
    implementation("com.amap.api:location:6.4.6")
}
```

#### AndroidManifest.xml 权限 + API Key

```xml
<!-- 定位权限 -->
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION" />
<!-- 网络权限 -->
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
<uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />

<application ...>
    <!-- 高德 API Key -->
    <meta-data
        android:name="com.amap.api.v2.apikey"
        android:value="${AMAP_API_KEY}" />
</application>
```

#### MainActivity.java 定位核心代码

```java
public class MainActivity extends AppCompatActivity implements AMapLocationListener {

    private AMapLocationClient locationClient;

    private void startLocation() {
        locationClient = new AMapLocationClient(getApplicationContext());
        locationClient.setLocationListener(this);

        AMapLocationClientOption option = new AMapLocationClientOption();
        option.setLocationMode(AMapLocationClientOption.AMapLocationMode.Hight_Accuracy);
        option.setNeedAddress(true);
        option.setInterval(2000);
        option.setOnceLocation(false);
        option.setLocationCacheEnable(true);

        locationClient.setLocationOption(option);
        locationClient.startLocation();
    }

    @Override
    public void onLocationChanged(AMapLocation location) {
        if (location != null && location.getErrorCode() == 0) {
            // 定位成功 — 获取 纬度/经度/地址/省/市/区/街道/定位类型/精度
        } else if (location != null) {
            // 定位失败 — 检查 location.getErrorCode() + getErrorInfo()
        }
    }

    @Override
    protected void onDestroy() {
        if (locationClient != null) {
            locationClient.stopLocation();
            locationClient.onDestroy();
        }
        super.onDestroy();
    }
}
```

### 6. ProGuard 规则

```pro
-keep class com.amap.api.location.** { *; }
-keep class com.amap.api.fence.** { *; }
-keep class com.amap.api.trace.** { *; }
-dontwarn com.amap.api.**
```

## 使用流程

1. 在高德控制台创建应用 → 添加 Android Key
2. 安全码填入 `SHA1;PackageName`
3. 将获取的 Key 填入 `app/build.gradle.kts` 的 `AMAP_API_KEY`
4. 用 Android Studio 打开项目，Sync Gradle
5. 编译运行到已连接的 Android 设备

## 坑与注意

- **debug.keystore 不存在**：首次开发需要生成，keytool 在 JDK 的 bin/ 目录下
- **安全码区分大小写**：SHA1 冒号分隔符统一大写字母，包名与实际 AndroidManifest 的 package/namespace 一致
- **定位权限**：Android 6.0+ 需要运行时请求权限；Android 14+ 需要 `POST_NOTIFICATIONS` 权限
- **发布版本**：用 release 签名证书重新提取 SHA1，替换控制台的安全码
- **无 Android SDK 环境**：无法在本机编译时，项目结构完整可在 Android Studio 机器上直接打开
- **Gradle Wrapper 下载**：`gradle wrapper` 任务可以在 build.gradle 缺少 Android SDK 时失败，此时直接下载 gradle-wrapper.jar 并手动创建 gradlew 脚本即可绕过
