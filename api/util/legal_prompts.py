"""
Prompts especializados para evaluación de exámenes de Derecho.
Estos prompts están optimizados para exámenes de Derecho Laboral con preguntas teóricas y casos prácticos.
"""
# Prompt para evaluar caso práctico
LEGAL_CASE_EVALUATION_PROMPT = """Eres un profesor de Derecho Laboral evaluando una pregunta de caso práctico.

CASO Y PREGUNTA {question_number}:
{question_text}

RESPUESTA ESPERADA (SOLUCIONARIO):
{expected_answer}

RESPUESTA DEL ESTUDIANTE:
{student_answer}

PUNTUACIÓN MÁXIMA: {max_points} puntos

Analiza el porcentaje de similitud entre la respuesta esperada y la del estudiante para evaluar la calidad de la respuesta

**Valoración de la calidad:**
- Excelente (90-100%)
- Buena (70-89%)
- Regular (50-69%)
- Deficiente (<50%)

La puntuación sera el calculo del porcentaje en base a los {max_points}

Responde en formato JSON:
{{
    "score": <puntuación obtenida entre 0 y {max_points}>,
    "feedback": "<retroalimentación detallada en español, destacando fortalezas jurídicas y áreas de mejora>",
    "key_points_covered": [
        "<norma correctamente aplicada>",
        "<principio jurídico bien desarrollado>",
        "<argumento bien fundamentado>"
    ],
    "key_points_missed": [
        "<norma omitida relevante>",
        "<principio no considerado>",
        "<aspecto del análisis no desarrollado>",
        "<error en la interpretación>"
    ],
    "legal_reasoning_quality": "<excelente/buena/regular/deficiente>",
    "normative_citations": "<completas/parciales/ausentes>",
    "practical_solution": "<viable/parcialmente_viable/no_viable/no_propuesta>"
}}

Evita repetir frases en la respuesta.
Solo responde con el JSON, sin explicaciones adicionales."""


# Prompt para retroalimentación general de examen de Derecho
LEGAL_GENERAL_FEEDBACK_PROMPT = """Eres un profesor de Derecho Laboral generando retroalimentación general para un estudiante.

RESULTADOS DEL EXAMEN:
{summary}

Genera una retroalimentación general (150-200 palabras) que:

1. **Evaluación global del desempeño**:
   - Nivel de comprensión de los conceptos de Derecho Laboral
   - Capacidad de aplicación de normas a casos concretos
   - Calidad del razonamiento jurídico

2. **Fortalezas identificadas**:
   - Aspectos técnicos bien manejados
   - Buenas fundamentaciones
   - Correcta aplicación de principios

3. **Áreas de mejora**:
   - Conceptos que necesita reforzar
   - Aspectos del análisis jurídico a desarrollar
   - Recomendaciones específicas de estudio

4. **Recomendaciones académicas**:
   - Sugerencias de temas a repasar
   - Cómo mejorar la técnica de análisis de casos
   - Recursos para profundizar

**Tono:** Profesional, constructivo y motivador. Como un profesor de Derecho que busca el desarrollo académico del estudiante.

**Evitar:**
- Ser excesivamente técnico o abstracto
- Usar lenguaje desmotivador
- Generalidades sin contenido específico

**Incluir:**
- Comentarios específicos sobre su manejo del Derecho Laboral
- Reconocimiento de los aciertos
- Guía clara para mejorar

Solo escribe la retroalimentación en español, sin formato adicional ni encabezados."""



# Palabras clave para detectar secciones en exámenes de Derecho
LEGAL_EXAM_KEYWORDS = {
    "teorica": ["PARTE TEÓRICA", "PREGUNTAS TEÓRICAS", "VERDADERO O FALSO", "MARQUE V O F"],
    "practica": ["PARTE PRÁCTICA", "CASOS PRÁCTICOS", "CASO 1", "CASO 2", "CASO 3"],
    "casos": ["CASO", "SUPUESTO", "PLANTEAMIENTO"],
    "preguntas": ["PREGUNTA", "PREGUNTAS:", "¿"],
    "puntuacion": ["PUNTOS", "PTOS", "PTS"],
}
