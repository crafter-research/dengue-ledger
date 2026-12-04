# Borrador de Solicitud de Acceso a la Información Pública (Ley N.° 27806)

- **Remitente previsto (vía `mailroom` tras despliegue a prod):** `railly@crafterstation.com`
- **Estado:** Borrador listo para revisión y envío (NO enviado todavía).
- **Entidades destinatarias sugeridas:**
  1. **Centro Nacional de Epidemiología, Prevención y Control de Enfermedades (CDC Perú - MINSA)** — Mesa de Partes / Transparencia MINSA (`transparencia@minsa.gob.pe` / plataforma SAIP `minsa.gob.pe/transparencia`)
  2. **DIRIS Lima Norte, DIRIS Lima Sur, DIRIS Lima Centro y DIRIS Lima Este** — Transparencia / Vigilancia Vectorial

---

## Correo 1 — Al CDC Perú (MINSA)

**Asunto:** Solicitud de Acceso a la Información Pública (Ley N.° 27806) — Metadatos técnicos de Sala Situacional Diaria de Dengue 2026 y agregados anónimos para vigilancia abierta

Estimados responsables de Acceso a la Información Pública del Ministerio de Salud / CDC Perú:

Al amparo de la Ley N.° 27806, Ley de Transparencia y Acceso a la Información Pública, y su TUO (D.S. N.° 021-2019-JUS), solicito en formato digital abierto (CSV o Parquet) la siguiente información **estrictamente agregada y anonimizada** (sin ningún dato personal ni direcciones domiciliarias, en pleno cumplimiento de la Ley N.° 29733):

1. **Definición técnica de semana epidemiológica en `sala_diaria_dengue.html`:** confirmar si las series semanales `2023`, `2024`, `2025`, `2026 Conf.` y `2026 Prob.` publicadas en la Sala Situacional Diaria del CDC corresponden a **fecha de inicio de síntomas** o a **fecha de notificación/diagnóstico**, y si los casos probables posteriormente descartados se restan de las semanas anteriores.
2. **Cortes diarios o semanales históricos de 2026 (SE 01 a la fecha):** tabla agregada de `(fecha_corte, departamento, semana_epidemiologica, casos_confirmados, casos_probables)` que permita medir de manera transparente la curva de maduración por retraso de notificación (*reporting delay*).
3. **Agregados semanales por distrito o grilla anónima (2026):** tabla de `(ubigeo_distrito, semana_epidemiologica, casos_totales)` — o alternativamente agregados en **celdas H3 (resolución 8) o jurisdicción de microred/EESS** con supresión de celdas menores a 5 — para permitir análisis ciudadano y científico de evolución semanal sin comprometer la privacidad de pacientes ni depender del aplicativo Shiny (`shiny_dengue_heatmap_web`).
4. **Conciliación de defunciones 2026:** criterios técnicos de actualización que explican las variaciones entre comunicados públicos de fines de noviembre y la Sala Situacional Diaria de diciembre de 2026 (defunciones relacionadas a dengue vs. en investigación).

Solicito la remisión electrónica de la respuesta al correo `railly@crafterstation.com`. Este pedido tiene fines estrictamente de investigación abierta y utilidad pública (proyecto `dengue-ledger`, Crafter Research: `https://crafter.ing/dengue`).

Atentamente,

**Railly Hugo Quispe**
Crafter Research / Crafter Station
Correo: `railly@crafterstation.com`
DNI: `[COMPLETAR ANTES DE ENVIAR]`

---

## Correo 2 — A las 4 DIRIS de Lima Metropolitana (Norte, Sur, Centro, Este)

**Asunto:** Solicitud de Acceso a la Información Pública (Ley N.° 27806) — Registro georreferenciado de ovitrampas e índice aédico 2026

Estimados responsables de Acceso a la Información Pública:

Al amparo de la Ley N.° 27806, Ley de Transparencia y Acceso a la Información Pública, solicito en formato digital abierto (CSV o GeoJSON) la información de **vigilancia entomológica del vector *Aedes aegypti* correspondiente al año 2026 (SE 01 a la semana más reciente disponible)** en su jurisdicción:

1. **Red de ovitrampas 2026:** registro por código de ovitrampa, semana epidemiológica, condición (instalada / positiva / negativa), número de huevos (cuando aplique), distrito y coordenadas referenciales de la trampa (o grilla H3 / sector sanitario), siguiendo un formato equivalente al publicado por DIRIS Lima Este en su portal ArcGIS hasta la SE 12 de 2026.
2. **Índice aédico (IA%) por distrito y jurisdicción de establecimiento de salud (EESS) en 2026:** viviendas inspeccionadas, viviendas positivas e IA% por mes o semana.

Al tratarse estrictamente de vigilancia del vector (*Aedes aegypti*) y no de registros clínicos ni domicilios de pacientes, esta información es de altísimo valor para alertar tempranamente a las familias sin riesgo alguno bajo la Ley N.° 29733.

Solicito la remisión electrónica al correo `railly@crafterstation.com`.

Atentamente,

**Railly Hugo Quispe**
Crafter Research / Crafter Station
Correo: `railly@crafterstation.com`
DNI: `[COMPLETAR ANTES DE ENVIAR]`
