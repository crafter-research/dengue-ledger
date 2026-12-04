# PREREG.md — Experimento X2 / dengue-ledger (Crafter Research)

- **Identificador:** `X2 / dengue-ledger`
- **Estado:** Preregistrado antes de parsear diffs del periodo prospectivo y antes de parsear la captura histórica de Wayback Machine (`2026-10-31`).
- **Fecha de sello inicial:** `2026-12-03` (anclado en `proofs/PREREG.md.ots` mediante OpenTimestamps).
- **Autor de datos y métodos (ingeniería):** Railly Hugo Quispe (`Crafter Research`).
- **Firmante epidemiológico externo:** *Pendiente de asignación (búsqueda abierta).* Regla dura: sin firmante humano externo con dominio epidemiológico nombrado en este archivo, no se publican afirmaciones epidemiológicas ni se libera `B1` en tiempo real (solo se liberan datos agregados, hashes y métodos).
- **Fecha de fin de la corrida:** Semana Epidemiológica **SE 26 de 2027** (consolidación final del oráculo en **SE 34 de 2027**).

---

## 1. Fuente primaria, privacidad y oráculo grado B

### 1.1 Fuente única v1
- Endpoint: `https://app7.dge.gob.pe/maps2/sala_diaria_dengue.html` (R Flexdashboard oficial del CDC Perú).
- Clave de versión inmutable: `(sha256, cut_ts)` donde `sha256` se calcula sobre los bytes HTML descomprimidos canónicos y `cut_ts` se extrae de la cabecera declarada por el CDC en el HTML.
- Captura horaria condicional (`If-Modified-Since` + dedupe por `sha256`).

### 1.2 Invariante de privacidad (Ley 29733)
- Los bytes HTML crudos (que incluyen tablas distritales con `Fallecidos` y `Dengue grave`, widgets `[4]`, `[6]` y `[7]`) se almacenan **únicamente en almacenamiento privado** (`raw/` local excluido de git y/o bucket privado Cloudflare R2).
- Nunca se calculan ni se publican diffs diarios o semanales de `Fallecidos` o `Grave` por distrito.
- Los artefactos públicos del ledger contienen únicamente `hashes.jsonl`, recibos `.ots`, `manifest.json` y series agregadas sobre las 25 unidades canónicas departamentales.
- No se ingiere ni se raspa `shiny_dengue_heatmap_web` (domicilios geocodificados, sesgo IPRESS y cuota 503).

### 1.3 Target y unidades canónicas (lista cerrada)
- **Variable objetivo (`y`):** total de casos semanales **`Confirmados + Probables`** (nunca confirmados solos, debido al rezago de procesamiento de laboratorio en NetLab).
- **Unidades espaciales (`25`):** los 24 departamentos del Perú más la Provincia Constitucional del Callao, reconciliados sin doble conteo (`LIMA = Lima Metropolitana + Lima Región`; departamentos ausentes en un corte, como Huancavelica o Tacna con 0 casos, se completan explícitamente con `0`). Quedan fuera del target Perú nacional y las 4 DIRIS individuales para evitar solapamiento.
- **Semanas elegibles:** únicamente semanas epidemiológicas **cerradas** (nunca la semana en curso).
- **Regla de enunciación:** el modelo predice *"el conteo que publicará el CDC para esta semana y departamento al cumplirse `k` semanas"*, nunca *"los casos reales en la población"*.

### 1.4 Regla mecánica para fijar la ventana de consolidación `k`
Para evitar elegir la verdad a posteriori, `k` se fija mecánicamente mediante un único piloto exploratorio sobre el par de capturas públicas de Wayback Machine (`2026-10-31` contra `2026-12-03`, donde SE 39 pasa de ~4 a ~8,7 semanas de edad), ejecutado **únicamente después** de commitear y sellar este `PREREG.md`:
- Si la revisión mediana departamental entre la edad 4 semanas y la edad >= 8 semanas es **<= 3%**, el oráculo primario es **`k = 4`** semanas (y `k = 8` se reporta como secundario).
- En caso contrario (o si el par de Wayback resulta inutilizable por truncamiento o drift), el oráculo primario es **`k = 8`** semanas (con corte de miércoles a las `k` semanas, reportando `k = 4` como secundario).

---

## 2. Creencias falsables y condiciones de kill

### Creencia B0 — Medición de truncamiento en la cola
- **Contaminación declarada:** como los conteos de SE 46-48 de 2026 fueron observados durante el diseño, `B0` queda contaminada para semanas <= SE 48 y se evalúa **estrictamente desde SE 49 de 2026 en adelante**.
- **Afirmación:** el conteo nacional de la última semana cerrada a 4 días de su cierre es menor al **85%** de su valor consolidado a `k` semanas en al menos **6 de 8** semanas consecutivas evaluadas.
- **Condición de kill:** completitud >= **90-95%** en la mayoría de los 25 departamentos canónicos, o cambio estructural de la fuente que deje de exponer la serie semanal por departamento.

### Creencia B1 — Nowcast probabilístico en las últimas 3 semanas cerradas
- **Horizontes:** `h in {0, -1, -2}` (las tres semanas cerradas más recientes en cada corte semanal).
- **Modelo primario:** ODP / Binomial Negativo GLM fila+columna (Renshaw y Verrall) emitiendo los **23 cuantiles estándar de FluSight** (`0.01, 0.025, 0.05, 0.10, ..., 0.90, 0.95, 0.975, 0.99`). Si el piloto de revisiones muestra **>= 10%** de celdas `(se, lag)` con incremento negativo (por probables descartados), se activa desarrollo aditivo en lugar de multiplicativo.
- **Baselines obligatorios:** (1) conteo crudo publicado, y (2) persistencia plana de la última semana madura (`SE -3`).
- **Métrica primaria:** **Weighted Interval Score (WIS)** en escala `log(x + 1)`, agregado por semana con intervalos de confianza por bootstrap por bloques de semanas (la escala natural se reporta como secundaria).
- **Protocolo commit-reveal y gate de revelación en vivo:** cada semana los 23 cuantiles se sellan mediante hash SHA-256 + OpenTimestamps antes del cierre y se revelan al resolverse el oráculo. `B1` solo pasa a mostrarse en tiempo real en la web cuando cumpla simultáneamente:
  1. `>= 8` semanas resueltas en commit-reveal,
  2. cobertura empírica del intervalo al 90% dentro de `[80%, 97%]`, y
  3. firma humana de un epidemiólogo externo nombrado.
- **Condición de kill:** `WIS_relativo >= 1.0` frente a la persistencia de la semana madura (`SE -3`) tras `12` semanas resueltas, o cobertura al 90% `< 70%`.

### Creencia B2 — Pronóstico prospectivo a 1-4 semanas (Fase 2, reescritura de X2)
- **Bloqueo de inicio:** no arranca hasta acumular `>= 10` semanas de triángulo propio de revisiones **y** contar con firmante epidemiológico externo. Requiere un anexo `PREREG-B2.md` sellado antes de puntuar retadores climáticos o de serotipos.
- **Baselines:** persistencia en escala log, `seasonal-naive` y AR-NegBin con armónicos de Fourier.
- **Regla de resultado:** confirmatoria solo si la cota superior del IC 90% del WIS relativo queda `< 1.0`; muere si la estimación puntual es `>= 1.0` al cierre (SE 26 de 2027); en la zona intermedia se declara "no concluyente".

---

## 3. Guardas operativas y cementerio

- **Banner `congelado`:** automático si el último corte exitoso supera **48 horas**.
- **Pausa declarada:** si la fuente cae o presenta drift de esquema sin resolver por **> 7 días**.
- **Cierre `interrumpido` en cementerio:** si la interrupción supera **14-21 días** (nunca se reporta como éxito parcial).
- **Cierre final:** tras SE 34 de 2027 la página se congela en una nota final pública con marcador completo de victorias, derrotas y cementerio de creencias descartadas.
