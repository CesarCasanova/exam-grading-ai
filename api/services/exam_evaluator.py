import re
import json
import requests
from typing import List
from models.schemas import StudentExamResult, QuestionFeedback

from util.default_prompts import (
    DEFAULT_PROMPT,
    QUESTION_PROMPT,
    FEEDBACK_PROMPT
)


class ExamEvaluator:
    """Evalúa exámenes de estudiantes usando Ollama."""

    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "llama:3.2"):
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
        self.exam_type = "general"  # Puede ser: general, legal, engineering, etc.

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

    def set_solution(self, solution_text: str):
        """Guarda la solución del examen en memoria y detecta el tipo."""
        #self.exam_type = self._detect_exam_type(solution_text)
        #print(f"Tipo de examen detectado: {self.exam_type}")
        self.exam_structure = self.parse_exam_structure(solution_text)
        self.solution_text = solution_text

    def get_exam_structure(self) -> dict:
        return self.exam_structure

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
        #if self.exam_type == "legal":
        #    print("parsing legal")
        #    prompt = LEGAL_EXAM_STRUCTURE_PROMPT.format(text=text)
        #else:
        #    print("parsing default")
        prompt = DEFAULT_PROMPT.format(text=text)

        response = self._call_ollama(prompt)
        # Extraer JSON de la respuesta
        print("response", response)
        print("repr", repr(response))
        structure = json.loads(response)
        print("type", type(structure))
        return structure

#        except Exception as e:
#            print(f"Error analizando estructura con Ollama: {e}")
#            return self._manual_parse_structure(text)

    def evaluate_exam(self, student_text: str, student_name: str) -> StudentExamResult:
        """
        Evalúa el examen de un estudiante.

        Args:
            student_text: Texto del examen del estudiante
            student_name: Nombre del estudiante

        Returns:
            Resultado de la evaluación
        """
        #if not self.has_solution():
        #    raise ValueError("No hay solución cargada. Usa set_solution() primero.")

        questions_feedback = []
        total_score = 0.0
        exam_student_structure = self.parse_exam_structure(student_text)
        # Evaluar cada pregunta
        for key, question_info in enumerate(self.exam_structure['questions']):
            feedback = self._evaluate_question(
                question_info,
                exam_student_structure['questions'][key]['answer']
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

    def _evaluate_question(self, question_info: dict, student_answer: str) -> QuestionFeedback:
        """Evalúa una pregunta específica usando Ollama con prompts especializados."""

        # Detectar si es V/F o caso práctico
        question_type = question_info.get('question_type', 'pregunta_simple')

        if question_type == 'verdadero_falso':
            # Usar prompt especializado para V/F
            score = 0
            vf_correct = False
            if student_answer == question_info.get('answer'):
                score = question_info.get('points')
                vf_correct = True

            evaluation = {
                "score": score,
                "feedback": "",
                "key_points_covered": [],
                "key_points_missed": [],
                "vf_correct": vf_correct,
            }
        else:
            # Usar prompt especializado para caso práctico
            prompt = QUESTION_PROMPT.format(
                question_number=question_info['question_number'],
                question_text=question_info['question_text'],
                expected_answer=question_info.get('answer', ''),
                student_answer=student_answer,
                max_points=question_info['points']
            )

            response = self._call_ollama(prompt)
            print("response", response)
            evaluation = json.loads(response)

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

    def _generate_general_feedback(self, score: float, max_score: float, questions: List[QuestionFeedback]) -> str:
        """Genera retroalimentación general usando Ollama con prompts especializados."""

        percentage = (score / max_score * 100) if max_score > 0 else 0

        summary = f"Puntuación total: {score}/{max_score} ({percentage:.1f}%)\n\n"
        summary += "Resumen por pregunta:\n"

        for q in questions:
            q_percentage = (q.score / q.max_score * 100) if q.max_score > 0 else 0
            summary += f"- Pregunta {q.question_number}: {q.score}/{q.max_score} puntos ({q_percentage:.1f}%)\n"

        # Usar prompt especializado si es examen de Derecho
        prompt = FEEDBACK_PROMPT.format(summary=summary)

        try:
            response = self._call_ollama(prompt, max_tokens=300)
            return response.strip()
        except Exception:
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

    def _call_ollama(self, prompt: str, max_tokens: int = 10000, temperature: float = 0.1) -> str:
        """Realiza una llamada a la API de Ollama."""

        with open("prompt.txt", "wb") as buffer:
            buffer.write(prompt.encode("utf-8"))

        url = f"{self.ollama_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }

        try:
            response = requests.post(url, json=payload, timeout=720)
            response.raise_for_status()

            result = response.json()
            print("result", result)
            raw = result.get('response', '')
            clean = re.sub(r"^```json\s*", "", raw.strip())
            clean = re.sub(r"\s*```$", "", clean)
            return clean

        except requests.exceptions.RequestException as e:
            raise Exception(f"Error llamando a Ollama: {str(e)}")
