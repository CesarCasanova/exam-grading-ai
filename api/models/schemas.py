from pydantic import BaseModel, Field
from typing import List, Optional

class QuestionFeedback(BaseModel):
    """Retroalimentación de una pregunta individual."""
    question_number: int = Field(..., description="Número de la pregunta")
    question_text: str = Field(..., description="Texto de la pregunta")
    student_answer: str = Field(..., description="Respuesta del estudiante")
    score: float = Field(..., description="Puntuación obtenida")
    max_score: float = Field(..., description="Puntuación máxima posible")
    feedback: str = Field(..., description="Retroalimentación detallada")
    key_points_covered: List[str] = Field(default=[], description="Puntos clave cubiertos")
    key_points_missed: List[str] = Field(default=[], description="Puntos clave omitidos")


class StudentExamResult(BaseModel):
    """Resultado de la evaluación de un examen de estudiante."""
    student_name: str = Field(..., description="Nombre del estudiante o archivo")
    total_score: float = Field(..., description="Puntuación total obtenida")
    max_score: float = Field(..., description="Puntuación máxima posible")
    percentage: float = Field(..., description="Porcentaje obtenido")
    general_feedback: str = Field(..., description="Retroalimentación general")
    questions_feedback: List[QuestionFeedback] = Field(..., description="Retroalimentación por pregunta")


class ExamEvaluationResponse(BaseModel):
    """Respuesta con los resultados de evaluación de todos los estudiantes."""
    total_students: int = Field(..., description="Número total de estudiantes evaluados")
    results: List[StudentExamResult] = Field(..., description="Resultados individuales")


class ExamStructure(BaseModel):
    """Estructura del examen extraída."""
    total_questions: int
    questions: List[dict]
    total_points: float
