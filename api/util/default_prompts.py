DEFAULT_PROMPT = """Analiza el siguiente examen y extrae su estructura. 

1. Identificar las preguntas de Verdadero/Falso, indicar solamente V o F en la respuesta, el puntaje de cada pregunta de Verdadero/Falso debe calcularse por partes iguales del puntaje total de la sección.
2. Identificar las preguntas simples.
3. Identificar los casos prácticos con múltiples sub-preguntas y sus respuestas, colocar exactamente la respuesta brindada sin resumir .
4. Calcular el puntaje por pregunta si no esta especificado.

Examen:
{text}

Responde en formato JSON con esta estructura:
{{
    "questions": [
        {{
            "question_number": 1,
            "question_type": "verdadero_falso" o "caso_practico" o "pregunta_simple",
            "question_text": "texto de la pregunta, o sub-pregunta del caso",
            "points": puntos asignados,
            "answer": "respuesta esperada"
        }}
    ],
    "total_points": suma total de puntos
}}
No repetir frases. Solo responde con el JSON, sin explicaciones adicionales.

"""

FEEDBACK_PROMPT = """Eres un profesor generando retroalimentación general para un estudiante. Basándote en los siguientes resultados, proporciona comentarios constructivos y motivadores.

{summary}

Genera una retroalimentación general (máximo 200 palabras) que:
1. Reconozca los puntos fuertes
2. Identifique áreas de mejora
3. Ofrezca consejos constructivos
4. Sea motivadora y profesional

Solo escribe la retroalimentación, sin formato adicional."""

QUESTION_PROMPT = """Eres un profesor evaluando un examen. Compara la respuesta del estudiante con la solución esperada y proporciona una calificación.

PREGUNTA {question_number}:
{question_text}

SOLUCIÓN ESPERADA:
{expected_answer}

RESPUESTA DEL ESTUDIANTE:
{student_answer}

PUNTUACIÓN MÁXIMA: {max_points} puntos

Evalúa la respuesta y responde en formato JSON:
{{
    "score": <puntuación obtenida entre 0 y {max_points}>,
    "feedback": "<retroalimentación constructiva>",
    "key_points_covered": ["<punto clave 1>", "<punto clave 2>"],
    "key_points_missed": ["<punto omitido 1>", "<punto omitido 2>"]
}}

Criterios de evaluación:
- Exactitud de la respuesta
- Completitud de la explicación
- Uso correcto de conceptos
- Claridad y coherencia

Solo responde con el JSON, sin explicaciones adicionales."""
