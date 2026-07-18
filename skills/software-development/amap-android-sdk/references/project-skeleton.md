# Android 项目骨架 — 高德定位 SDK 集成

创建于 2026-06-28，基于 `com.psyche.kelivo` 项目。

## 文件清单

### 根目录

| 文件 | 用途 |
|------|------|
| `settings.gradle.kts` | 项目设置，声明高德 Maven 仓库 |
| `build.gradle.kts` | 根构建文件，声明 AGP 版本 |
| `gradle.properties` | JVM 参数、AndroidX 开关 |
| `gradlew` / `gradlew.bat` | Gradle Wrapper 启动脚本 |
| `gradle/wrapper/gradle-wrapper.jar` | Wrapper JAR（Gradle 8.9） |
| `gradle/wrapper/gradle-wrapper.properties` | Wrapper 配置（指向 Gradle 8.9） |

### app 模块

| 文件 | 用途 |
|------|------|
| `app/build.gradle.kts` | 应用构建配置：namespace, minSdk(24), targetSdk(36), 高德 location:6.4.6 |
| `app/proguard-rules.pro` | 高德 SDK 混淆规则 |
| `app/src/main/AndroidManifest.xml` | 定位权限、网络权限、API Key meta-data |
| `app/src/main/java/com/psyche/kelivo/MainActivity.java` | 高德定位完整实现（持续定位、地址解析） |
| `app/src/main/res/layout/activity_main.xml` | ConstraintLayout 布局：标题、定位结果卡片 |
| `app/src/main/res/drawable/bg_card.xml` | 卡片圆角白色背景 shape |
| `app/src/main/res/values/strings.xml` | `app_name` = Kelivo |
| `app/src/main/res/values/themes.xml` | Material3 Light NoActionBar 主题 |

## settings.gradle.kts 要点

```kotlin
dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
        maven("https://developer.huawei.com/repo/")
    }
}
```

## app/build.gradle.kts 要点

- `compileSdk = 36`, `minSdk = 24`, `targetSdk = 36`
- `buildConfigField("String", "AMAP_API_KEY", "\"你的高德APIKey\"")` — 通过 BuildConfig.AMAP_API_KEY 访问
- 依赖：`com.amap.api:location:6.4.6`

## 权限清单

```
ACCESS_FINE_LOCATION — GPS 精确定位
ACCESS_COARSE_LOCATION — 网络辅助定位
ACCESS_BACKGROUND_LOCATION — 后台定位 (Android 10+)
INTERNET — 网络请求
ACCESS_NETWORK_STATE — 网络状态检测
ACCESS_WIFI_STATE — WiFi 辅助定位
POST_NOTIFICATIONS — 前台服务通知 (Android 14+)
```

## Java 核心类

`MainActivity.java` 实现了：
1. `AMapLocationListener` 接口接收定位回调
2. 运行时权限请求（`ActivityCompat.requestPermissions`）
3. `AMapLocationClient` 初始化和生命周期管理
4. 定位参数配置：高精度、持续定位、返回地址信息、2秒间隔
5. 定位成功显示：纬度/经度/地址/省/市/区/街道/定位类型/精度
6. `onDestroy` 释放定位客户端资源
