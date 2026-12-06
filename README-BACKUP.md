# ☁️ Respaldo — Motion Graphics Studio v2

## Qué se respalda y dónde

| Capa | Qué guarda | Dónde |
|---|---|---|
| **Local (siempre)** | Biblioteca completa en SQLite (`data/studio.db`) | En el servidor, gratis, sin cuenta |
| **Exportar local** | ZIP con `studio.db` + `videos.json` (metadatos) | Botón en Administración → “Descargar respaldo local” |
| **Nube (opcional)** | Metadatos de videos + ajustes (sin tokens, sin MP4) | **Supabase** (Postgres gratis) |

> Los MP4 no se suben a Supabase (ocuparían el límite gratis). Guarda tus MP4
> descargados aparte. El respaldo guarda el guion y los datos para recrearlos.

## Proveedor elegido: Supabase (gratis) — investigado 2026-12-06

- **Plan Free:** 500 MB de base de datos Postgres, 1 GB de archivos, 5 GB de
  transferencia al mes, 2 proyectos activos, **sin tarjeta de crédito**.
- **Pausa:** el proyecto gratis se pausa tras **1 semana sin actividad**; se
  reactiva con un clic en el panel de Supabase (Restore project).
- **Por qué Supabase y no otro:** es Postgres real (SQL, lo que pediste),
  tiene API REST lista (la app usa `requests`, sin cliente pesado), panel
  con editor SQL, y su Python es maduro. Fuentes: supabase.com/pricing y
  comparativas de planes gratis de noviembre-diciembre 2026.
- **Alternativa:** Neon Free (Postgres, 1 GB por proyecto, hasta 100 proyectos,
  100 horas de cómputo al mes, se apaga a los 5 min sin uso y **despierta solo**
  con la siguiente consulta, sin pausar una semana). Si prefieres Neon, crea
  el proyecto en https://neon.tech, copia su `DATABASE_URL` y úsalo con
  `psycopg` — el esquema SQL de `sql/supabase_schema.sql` (sin las políticas
  RLS) funciona igual en Neon. La app v2 trae Supabase ya cableado; Neon
  queda como alternativa documentada, no implementada.

## Paso a paso: crear tu cuenta y tu API en Supabase (gratis)

1. Entra en **https://supabase.com** → **Start your project** → crea cuenta
   con tu correo o con GitHub (gratis, sin tarjeta).
2. **New project** → nombre: `motion-graphics-studio` → pon una contraseña
   de base de datos (guárdala, no la necesita la app) → región cercana
   (ej. US East) → **Create new project**. Espera 1-2 minutos.
3. En el panel izquierdo → **SQL Editor** → **New query** → pega TODO el
   contenido de **`sql/supabase_schema.sql`** (viene en el ZIP) → **Run**.
   Debe decir “Success. No rows returned”.
4. Panel izquierdo → **Settings** (⚙️) → **API** → copia:
   - **Project URL** → `https://xxxx.supabase.co`
   - **service_role key** (la clave larga que empieza por `eyJhbGciOi…`,
     en “Project API keys”, **NO la anon key** para el respaldo del servidor).
   > ⚠️ La `service_role` es secreta: pégala solo en Administración de tu
   > Studio o como variable `SUPABASE_KEY` en Render. Nunca la subas a GitHub.
5. En tu Studio → **Administración** → sección **Respaldo en la nube** →
   pega la URL y la clave → **Guardar todo** → **Probar Supabase**.
   Debe decir “Conexión OK con Supabase”.
6. Pulsa **“Respaldar ahora en Supabase”**. A partir de ahí, cada video
   que termine se respalda solo automáticamente.

## Restaurar desde la nube

- Administración → **“Ver videos en la nube”**: lista lo guardado en Supabase.
- Si pierdes tu servidor (Render borra los archivos al redesplegar), vuelve
  a desplegar, pon las mismas claves de Supabase y usa **Importar respaldo**
  con el ZIP local que descargaste antes (ese es el respaldo completo).

## Límites honestos

- Supabase Free: 500 MB, 2 proyectos, pausa tras 1 semana sin actividad.
- El respaldo en la nube guarda metadatos, no los MP4.
- Render gratis también borra `data/` y `output/` al reiniciar/redesplegar:
  por eso existen los dos respaldos (local ZIP + Supabase). Descarga el ZIP
  local cada semana si haces muchos videos.
