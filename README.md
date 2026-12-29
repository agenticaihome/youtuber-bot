# Self-Optimizing Content System — Niche-Based

Este proyecto define un **sistema general de generación y publicación de contenido**, orientado a **un nicho X**, capaz de producir distintos **formatos de video** (p. ej. música ambiental o videos explicativos) y **auto-optimizarse** en función del rendimiento observado en múltiples plataformas.

El sistema no está acoplado a un tipo de contenido concreto: la música ambiental es **un caso particular** dentro de una arquitectura más amplia.

---

## 🎯 Objetivo

Construir un sistema que:

* Opera dentro de **un nicho bien definido**
* Genera ideas nuevas basadas en datos históricos
* Produce videos con variación orgánica de parámetros
* Publica en varias plataformas (YouTube, X, etc.)
* Aprende qué combinaciones funcionan mejor

El foco está en **optimización iterativa**, no en producción masiva.

---

## 🧠 Arquitectura general

```
optimization_engine
        │
        ▼
concept_engine ──▶ content_engine ──▶ compositor ──▶ publisher
        │                │                 │              │
        └─────────────── analytics ◀────────┴──────────────┘
                         │
                   parameter_store
```

Sistema con **feedback cerrado**, extensible a múltiples formatos y plataformas.

---

## 🔁 Iteración básica del sistema

Cada iteración ejecuta el siguiente ciclo:

1. El **Optimization Engine** decide qué explorar o explotar
2. El **Concept Engine** genera una nueva idea concreta
3. El **Content Engine** produce el video (audio + visual)
4. El **Publisher** lo sube a plataformas
5. El **Analytics Engine** recoge métricas
6. Se actualizan los parámetros del sistema

Este ciclo se repite de forma continua.

---

## 1️⃣ Concept Engine (Generación de ideas)

Responsable de transformar el estado del sistema en una **idea accionable**.

### Espacio de parámetros (ejemplos)

* Tema / subtema
* Duración del video
* Formato (ambient / explicativo / mixto)
* Tono: serio ⇄ neutro ⇄ satírico
* Nivel de densidad informativa
* Ritmo narrativo
* Hora y plataforma de publicación

### Output (schema)

```json
{
  "concept_id": "uuid",
  "niche": "X",
  "format": "explanatory",
  "topic": "Why rain sounds help sleep",
  "duration_sec": 480,
  "tone": "neutral",
  "humor_level": 0.1,
  "music_profile_id": null,
  "visual_profile_id": "vp_04",
  "publish_targets": ["youtube", "x"]
}
```

El Concept Engine está **sesgado por datos históricos**, no es puramente aleatorio.

---

## 2️⃣ Content Engine (Generación de contenido)

Capa responsable de producir el material audiovisual según el formato elegido.

### Formatos soportados

* Música ambiental
* Videos explicativos
* (Extensible a otros: shorts, clips, narrados, etc.)

El formato define **qué submotor se activa**.

---

## 2.1 Submotor: Música ambiental

### Propósito

Generar audio y visuales diseñados para **consumo pasivo prolongado**.

### Parámetros típicos

* Duración larga (>1h)
* Baja variación
* Tono emocional estable
* Movimiento visual mínimo

### Componentes

* Motor musical procedural (o híbrido)
* Visuales loop + animación lenta
* Normalización y render largo

Este submotor prioriza **retención y tiempo total de sesión**.

---

## 2.2 Submotor: Videos explicativos

### Propósito

Transmitir información o ideas dentro del nicho.

### Parámetros típicos

* Duración corta–media (2–15 min)
* Narrativa estructurada
* Variación tonal controlada
* Densidad informativa ajustable

### Componentes

* Guion generado o asistido
* Voz sintética o humana
* Visuales:

  * Slides
  * B‑roll
  * Animaciones simples

Este submotor prioriza:

* Retención temprana
* Finalización del video

---

## 3️⃣ Compositor

Responsable de ensamblar todos los activos generados en un video final.

### Características

* Configuración declarativa
* Reproducibilidad
* Ajustes por plataforma (aspect ratio, duración)

---

## 4️⃣ Publisher (Multi‑plataforma)

Encargado de subir y programar el contenido.

### Plataformas objetivo

* YouTube (long-form / shorts)
* X (video nativo)
* Extensible a otras

Cada plataforma tiene:

* Límites propios
* Métricas específicas

---

## 5️⃣ Analytics Engine

Recolecta y normaliza métricas desde cada plataforma.

### Métricas comunes

* Impresiones
* CTR
* Retención
* Tiempo de visualización

### Métricas dependientes del formato

* Ambient: tiempo total de sesión
* Explicativo: % de finalización

---

## 6️⃣ Optimization Engine

Núcleo adaptativo del sistema.

### Variables optimizadas

* Tema
* Duración
* Formato
* Tono / humor / seriedad
* Estilo visual
* Perfil musical (si aplica)

### Estrategia

* Optimización local dentro del nicho
* Exploración limitada y orgánica
* Decaimiento de datos antiguos

El sistema **no busca viralidad extrema**, sino estabilidad creciente.

---

## 7️⃣ Parameter Store

Fuente de verdad del sistema.

Contiene:

* Historial de iteraciones
* Parámetros y pesos
* Resultados por plataforma

Define el **comportamiento emergente** del sistema.

---

## 📈 Qué se aprende con el tiempo

* Qué duraciones funcionan mejor
* Qué tono maximiza retención
* Qué formatos conviven mejor
* Qué plataformas responden mejor a cada tipo de contenido

---

## 🚀 Roadmap

### Fase 1

* Un nicho
* Un formato principal

### Fase 2

* Múltiples formatos
* Optimización básica

### Fase 3

* Multi‑plataforma
* Sistema estable y autónomo

---

## 📜 Principio rector

> Cada video es un experimento controlado.
> El sistema existe para **mejorar el siguiente experimento**, no para maximizar el actual.

Este enfoque convierte la creación de contenido en un **proceso adaptativo continuo**.

---

## 🛠️ Instalación y uso (Fase 0)

Requiere Python 3.10 o posterior.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"

youtuber-bot init
youtuber-bot create --config config/niche_x.yaml --seed 7
youtuber-bot show <concept_id>
youtuber-bot verify <concept_id>
youtuber-bot publish <concept_id>   # solo simulación (dry-run)

python -m pytest
```

La misma configuración y la misma semilla producen el mismo `concept_id` y el
mismo manifiesto. Los experimentos no se pueden modificar ni borrar en la base
de datos. Esta versión no genera audio ni video, y no publica en ninguna plataforma.
