import re
import json
import requests
from typing import Dict, List, Optional
from models.schemas import StudentExamResult, QuestionFeedback
from util.parse import parse_response_content
from util.parse import fix_spanish_escapes


class ExamEvaluator:
    """Evalúa exámenes de estudiantes usando Ollama."""

    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "llama3.2"):
        """
        Inicializa el evaluador.

        Args:
            ollama_url: URL de la API de Ollama
            model: Modelo a usar (por defecto llama3.1, también puedes usar llama3.2, mistral, etc.)
        """
        self.ollama_url = ollama_url
        self.model = model
        self.solution_text = None
        self.exam_structure = None

    def check_ollama_connection(self) -> str:
        """Verifica la conexión con Ollama."""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags")
            if response.status_code == 200:
                models = response.json().get('models', [])
                return f"Conectado - Modelos disponibles: {len(models)}"
            return "Conectado pero no se pudieron listar modelos"
        except Exception as e:
            return f"No conectado: {str(e)}"

    def set_solution(self, solution_text: str, exam_structure: dict):
        """Guarda la solución del examen en memoria."""
        self.solution_text = solution_text
        self.exam_structure = exam_structure

    def has_solution(self) -> bool:
        """Verifica si hay una solución cargada."""
        return self.solution_text is not None

    def clear_solution(self):
        """Limpia la solución cargada."""
        self.solution_text = None
        self.exam_structure = None

    def parse_exam_structure(self, text: str) -> dict:
        """
        Analiza la estructura del examen para detectar preguntas.

        Args:
            text: Texto del examen

        Returns:
            Estructura del examen con preguntas detectadas
        """
        # Usar Ollama para analizar la estructura
        prompt = f"""Analiza el siguiente examen y extrae su estructura. Identifica cada pregunta, su número y su puntuación si está especificada.

Examen:
{text}

Responde en formato JSON con codificacion UTF-8 con esta estructura:
{{
    "questions": [
        {{
            "question_number": 1,
            "question_text": "texto de la pregunta",
            "points": 10,
            "answer": "respuesta esperada"
        }}
    ],
    "total_points": 100
}}

Solo responde con el JSON, sin explicaciones adicionales."""

        try:
            response = self._call_ollama(prompt)
            # Extraer JSON de la respuesta
            structure = json.loads(response)
            return structure

        except Exception as e:
            print(f"Error analizando estructura con Ollama: {e}")
            return self._manual_parse_structure(text)

    def _manual_parse_structure(self, text: str) -> dict:
        """Parse manual de la estructura como fallback."""
        # Buscar patrones comunes de preguntas
        patterns = [
            r'(?:Pregunta|Question)\s*(\d+)[:\.\)]\s*([^\n]+(?:\n(?!Pregunta|Question)[^\n]+)*)',
            r'(\d+)[:\.\)]\s*([^\n]+(?:\n(?!\d+[:\.\)])[^\n]+)*)',
        ]

        questions = []
        question_num = 1

        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.groups()) >= 2:
                    num = match.group(1) if match.group(1).isdigit() else question_num
                    question_text = match.group(2).strip()

                    questions.append({
                        'question_number': int(num) if isinstance(num, str) else num,
                        'question_text': question_text,
                        'points': 10,  # Puntuación por defecto
                        'answer': ''
                    })
                    question_num += 1

            if questions:
                break

        # Si no se encontraron preguntas, tratar todo como una sola pregunta
        if not questions:
            questions = [{
                'question_number': 1,
                'question_text': 'Examen completo',
                'points': 100,
                'answer': text
            }]

        total_points = sum(q['points'] for q in questions)

        return {
            'questions': questions,
            'total_points': total_points
        }

    def evaluate_exam(self, student_text: str, student_name: str) -> StudentExamResult:
        """
        Evalúa el examen de un estudiante.

        Args:
            student_text: Texto del examen del estudiante
            student_name: Nombre del estudiante

        Returns:
            Resultado de la evaluación
        """
        if not self.has_solution():
            raise ValueError("No hay solución cargada. Usa set_solution() primero.")

        questions_feedback = []
        total_score = 0.0

        # Evaluar cada pregunta
        for question_info in self.exam_structure['questions']:
            feedback = self._evaluate_question(
                question_info,
                student_text
            )
            questions_feedback.append(feedback)
            total_score += feedback.score

        max_score = self.exam_structure['total_points']
        percentage = (total_score / max_score * 100) if max_score > 0 else 0

        # Generar retroalimentación general
        general_feedback = self._generate_general_feedback(
            total_score,
            max_score,
            questions_feedback
        )

        return StudentExamResult(
            student_name=student_name,
            total_score=round(total_score, 2),
            max_score=max_score,
            percentage=round(percentage, 2),
            general_feedback=general_feedback,
            questions_feedback=questions_feedback
        )

    def _evaluate_question(self, question_info: dict, student_text: str) -> QuestionFeedback:
        """Evalúa una pregunta específica usando Ollama."""

        # Buscar la respuesta del estudiante para esta pregunta
        student_answer = self._extract_student_answer(
            student_text,
            question_info['question_number'],
            question_info['question_text']
        )

        # Prompt para Ollama
        prompt = f"""Eres un profesor evaluando un examen. Compara la respuesta del estudiante con la solución esperada y proporciona una calificación.

PREGUNTA {question_info['question_number']}:
{question_info['question_text']}

SOLUCIÓN ESPERADA:
{question_info.get('answer', 'Ver en el examen completo')}

RESPUESTA DEL ESTUDIANTE:
{student_answer}

PUNTUACIÓN MÁXIMA: {question_info['points']} puntos

Evalúa la respuesta y responde en formato JSON:
{{
    "score": <puntuación obtenida entre 0 y {question_info['points']}>,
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

        try:
            response = self._call_ollama(prompt)

            # Extraer JSON de la respuesta
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                evaluation = json.loads(json_match.group())

                return QuestionFeedback(
                    question_number=question_info['question_number'],
                    question_text=question_info['question_text'],
                    student_answer=student_answer,
                    score=float(evaluation.get('score', 0)),
                    max_score=float(question_info['points']),
                    feedback=evaluation.get('feedback', 'Sin retroalimentación disponible'),
                    key_points_covered=evaluation.get('key_points_covered', []),
                    key_points_missed=evaluation.get('key_points_missed', [])
                )

        except Exception as e:
            print(f"Error evaluando pregunta {question_info['question_number']}: {e}")

        # Fallback en caso de error
        return QuestionFeedback(
            question_number=question_info['question_number'],
            question_text=question_info['question_text'],
            student_answer=student_answer,
            score=0.0,
            max_score=float(question_info['points']),
            feedback=f"Error al evaluar: {str(e) if 'e' in locals() else 'Error desconocido'}",
            key_points_covered=[],
            key_points_missed=[]
        )

    def _extract_student_answer(self, student_text: str, question_number: int, question_text: str) -> str:
        """Extrae la respuesta del estudiante para una pregunta específica."""

        # Intentar encontrar la respuesta por número de pregunta
        patterns = [
            rf'(?:Pregunta|Question)\s*{question_number}[:\.\)]\s*(.*?)(?=(?:Pregunta|Question)\s*\d+|$)',
            rf'{question_number}[:\.\)]\s*(.*?)(?=\d+[:\.\)]|$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, student_text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()

        # Si no se encuentra, usar todo el texto (fallback)
        return student_text

    def _generate_general_feedback(self, score: float, max_score: float, questions: List[QuestionFeedback]) -> str:
        """Genera retroalimentación general usando Ollama."""

        percentage = (score / max_score * 100) if max_score > 0 else 0

        summary = f"Puntuación total: {score}/{max_score} ({percentage:.1f}%)\n\n"
        summary += "Resumen por pregunta:\n"

        for q in questions:
            summary += f"- Pregunta {q.question_number}: {q.score}/{q.max_score} puntos\n"

        prompt = f"""Eres un profesor generando retroalimentación general para un estudiante. Basándote en los siguientes resultados, proporciona comentarios constructivos y motivadores.

{summary}

Genera una retroalimentación general (máximo 200 palabras) que:
1. Reconozca los puntos fuertes
2. Identifique áreas de mejora
3. Ofrezca consejos constructivos
4. Sea motivadora y profesional

Solo escribe la retroalimentación, sin formato adicional."""

        try:
            response = self._call_ollama(prompt, max_tokens=300)
            return response.strip()
        except Exception as e:
            return f"Calificación: {percentage:.1f}%. {self._default_feedback(percentage)}"

    def _default_feedback(self, percentage: float) -> str:
        """Retroalimentación por defecto basada en el porcentaje."""
        if percentage >= 90:
            return "Excelente trabajo. Demuestras un dominio sólido del material."
        elif percentage >= 70:
            return "Buen trabajo. Hay algunas áreas que podrías reforzar."
        elif percentage >= 50:
            return "Trabajo aceptable. Revisa los conceptos clave para mejorar."
        else:
            return "Necesitas repasar los conceptos fundamentales del tema."

    def _call_ollama(self, prompt: str, max_tokens: int = 2000) -> str:
        """Realiza una llamada a la API de Ollama."""

        url = f"{self.ollama_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,  # Baja temperatura para respuestas más consistentes
                "num_predict": max_tokens
            }
        }
        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            result['response_parsed'] = parse_response_content(result['response'])
            result['response_clean'] = fix_spanish_escapes(result['response'])
            print("result", result)
            return result.get('response', '')

        except requests.exceptions.RequestException as e:
            raise Exception(f"Error llamando a Ollama: {str(e)}")
