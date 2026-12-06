# 📱 APK con AIDE — Motion Graphics Studio v2
## Qué es
Una app Android (Java, WebView) que abre tu Studio ya publicado en Render.
Al abrirla, muestra el **logo**, un spinner y **“Despertando el servidor…”**
mientras Render gratis despierta (puede tardar 30-60 s la primera vez).
Solo cuando el servidor responde HTTP 200 carga la página. Si falla, muestra
**Reintentar**. Los MP4 descargados van a la carpeta Descargas del teléfono.
El botón Atrás navega dentro de la web antes de salir.

## 1. Cambia SOLO la URL (2 sitios, misma URL)
1. `app/src/main/assets/config.json` → `"studio_url": "https://TU-APP.onrender.com"`
2. `app/src/main/res/values/strings.xml` → `<string name="studio_url">https://TU-APP.onrender.com</string>`
> La URL es la que te dio Render al desplegar la web (sin `/` al final).
> Si aún no desplegaste la web, sigue primero el README.md principal.

## 2. Compilar la APK en AIDE (en el teléfono)
1. Copia la carpeta `android-aide/` al teléfono (o ábrela desde tu GitHub en AIDE).
2. En AIDE: **Open project** → elige `android-aide/` → espera a que sincronice Gradle.
3. Si AIDE pide el Android SDK / Gradle, acepta la descarga (una sola vez).
4. **Run** (▶) → se instala la APK en tu teléfono.
5. Abre la app: verás el logo y “Despertando el servidor…”, luego tu Studio.

## 3. Si AIDE da error de Gradle
- AIDE trae su propio Gradle; si el proyecto pide una versión distinta, cambia
  `gradle/wrapper/gradle-wrapper.properties` a la que te pida AIDE (ej. 8.0).
- El `build.gradle` raíz usa Android Gradle Plugin 8.2.2. Si AIDE no lo
  soporta, baja a `7.4.2` en `build.gradle` y sincroniza de nuevo.
- No hay código nativo ni librerías `.so`: no necesitas NDK.

## Archivos
```
android-aide/
  settings.gradle  build.gradle  gradle/wrapper/gradle-wrapper.properties
  app/build.gradle  app/src/main/AndroidManifest.xml
  app/src/main/java/com/obisoft/motionstudio/
    SplashActivity.java  (logo + despertar Render, reintentos 5 min)
    MainActivity.java    (WebView + descargas MP4 + botón atrás)
    WakeUpHelper.java    (GET con timeout, HTTP 200 = despierto)
  app/src/main/res/layout/activity_splash.xml  activity_main.xml
  app/src/main/res/values/strings.xml  (studio_url)
  app/src/main/res/drawable/logo.png
  app/src/main/assets/config.json      (studio_url)
```
## Límites honestos
- La APK **NO** se compiló en esta VM: se validaron los Java con `javac`
  contra `android.jar` y los XML con un parser. La APK se construye en AIDE.
- Render gratis duerme: la primera carga puede tardar hasta 1 minuto; la
  pantalla de inicio lo explica y reintenta sola cada 5 s hasta 5 min.
- La app necesita internet. Sin conexión, muestra Reintentar.
