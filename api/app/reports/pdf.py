"""
Servicio para generar reportes PDF con las calificaciones y retroalimentación.
"""

from datetime import datetime
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


class PDFReportGenerator:
    """Generador de reportes PDF para resultados de exámenes."""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Configura estilos personalizados para el reporte."""

        # Título principal
        self.styles.add(
            ParagraphStyle(
                name="CustomTitle",
                parent=self.styles["Heading1"],
                fontSize=24,
                textColor=colors.HexColor("#0284c7"),
                spaceAfter=30,
                alignment=TA_CENTER,
                fontName="Helvetica-Bold",
            )
        )

        # Subtítulo
        self.styles.add(
            ParagraphStyle(
                name="CustomSubtitle",
                parent=self.styles["Heading2"],
                fontSize=16,
                textColor=colors.HexColor("#0369a1"),
                spaceAfter=20,
                fontName="Helvetica-Bold",
            )
        )

        # Información del estudiante
        self.styles.add(
            ParagraphStyle(
                name="StudentInfo",
                parent=self.styles["Normal"],
                fontSize=12,
                textColor=colors.HexColor("#334155"),
                spaceAfter=6,
                fontName="Helvetica",
            )
        )

        # Retroalimentación general
        self.styles.add(
            ParagraphStyle(
                name="GeneralFeedback",
                parent=self.styles["Normal"],
                fontSize=11,
                textColor=colors.HexColor("#1e293b"),
                spaceAfter=12,
                alignment=TA_JUSTIFY,
                fontName="Helvetica",
                leading=16,
            )
        )

        # Pregunta
        self.styles.add(
            ParagraphStyle(
                name="Question",
                parent=self.styles["Normal"],
                fontSize=11,
                textColor=colors.HexColor("#1e40af"),
                spaceAfter=8,
                fontName="Helvetica-Bold",
            )
        )

        # Respuesta del estudiante
        self.styles.add(
            ParagraphStyle(
                name="StudentAnswer",
                parent=self.styles["Normal"],
                fontSize=10,
                textColor=colors.HexColor("#475569"),
                spaceAfter=10,
                alignment=TA_JUSTIFY,
                fontName="Helvetica",
                leading=14,
                leftIndent=20,
            )
        )

        # Feedback de pregunta
        self.styles.add(
            ParagraphStyle(
                name="QuestionFeedback",
                parent=self.styles["Normal"],
                fontSize=10,
                textColor=colors.HexColor("#1e293b"),
                spaceAfter=10,
                alignment=TA_JUSTIFY,
                fontName="Helvetica",
                leading=14,
                leftIndent=20,
            )
        )

    def _get_score_color(self, percentage: float) -> colors.Color:
        """Retorna color según el porcentaje obtenido."""
        if percentage >= 90:
            return colors.HexColor("#10b981")  # Verde
        elif percentage >= 70:
            return colors.HexColor("#3b82f6")  # Azul
        elif percentage >= 50:
            return colors.HexColor("#f59e0b")  # Amarillo
        else:
            return colors.HexColor("#ef4444")  # Rojo

    def _get_score_label(self, percentage: float) -> str:
        """Retorna etiqueta según el porcentaje."""
        if percentage >= 90:
            return "Excelente"
        elif percentage >= 70:
            return "Bueno"
        elif percentage >= 50:
            return "Aceptable"
        else:
            return "Necesita Mejorar"

    def generate_report(self, result: dict[str, Any]) -> BytesIO:
        """
        Genera un reporte PDF para un estudiante.

        Args:
            result: Diccionario con los resultados del estudiante

        Returns:
            BytesIO con el PDF generado
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=0.75 * inch,
            leftMargin=0.75 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
        )

        story = []

        # Header
        story.append(Paragraph("Reporte de Evaluación", self.styles["CustomTitle"]))

        story.append(Spacer(1, 0.3 * inch))

        # Información del estudiante
        student_name = result["student_name"].replace(".pdf", "").replace(".docx", "").replace(".doc", "")
        story.append(Paragraph(f"<b>Estudiante:</b> {student_name}", self.styles["StudentInfo"]))

        story.append(
            Paragraph(
                f"<b>Fecha de evaluación:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}", self.styles["StudentInfo"]
            )
        )

        story.append(Spacer(1, 0.3 * inch))

        # Tabla de calificación general
        score_color = self._get_score_color(result["percentage"])
        score_label = self._get_score_label(result["percentage"])

        score_data = [
            ["Puntuación Total", "Puntuación Máxima", "Porcentaje", "Nivel"],
            [f"{result['total_score']:.2f}", f"{result['max_score']:.2f}", f"{result['percentage']:.1f}%", score_label],
        ]

        score_table = Table(score_data, colWidths=[1.5 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch])
        score_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0284c7")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 12),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                    ("TOPPADDING", (0, 0), (-1, 0), 12),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f1f5f9")),
                    ("TEXTCOLOR", (0, 1), (2, 1), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (3, 1), (3, 1), score_color),
                    ("FONTNAME", (3, 1), (3, 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 1), (-1, -1), 11),
                    ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ]
            )
        )

        story.append(score_table)
        story.append(Spacer(1, 0.4 * inch))

        # Retroalimentación general
        story.append(Paragraph("Retroalimentación General", self.styles["CustomSubtitle"]))

        feedback_text = result["general_feedback"].replace("\n", "<br/>")
        story.append(Paragraph(feedback_text, self.styles["GeneralFeedback"]))

        story.append(Spacer(1, 0.3 * inch))

        # Detalle por pregunta
        story.append(Paragraph("Detalle por Pregunta", self.styles["CustomSubtitle"]))

        for i, question in enumerate(result["questions_feedback"]):
            # Separador entre preguntas
            if i > 0:
                story.append(Spacer(1, 0.2 * inch))

            # Encabezado de pregunta
            q_percentage = (question["score"] / question["max_score"] * 100) if question["max_score"] > 0 else 0
            q_color = self._get_score_color(q_percentage)

            question_header = [
                [
                    f"Pregunta {question['question_number']}",
                    f"{question['score']:.1f} / {question['max_score']:.1f} pts",
                    f"{q_percentage:.0f}%",
                ]
            ]

            q_table = Table(question_header, colWidths=[3.5 * inch, 1.5 * inch, 1.5 * inch])
            q_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f2fe")),
                        ("TEXTCOLOR", (0, 0), (1, 0), colors.HexColor("#0369a1")),
                        ("TEXTCOLOR", (2, 0), (2, 0), q_color),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 11),
                        ("ALIGN", (0, 0), (0, 0), "LEFT"),
                        ("ALIGN", (1, 0), (-1, 0), "CENTER"),
                        ("PADDING", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#bae6fd")),
                    ]
                )
            )

            story.append(q_table)
            story.append(Spacer(1, 0.1 * inch))

            # Texto de la pregunta
            q_text = self._clean_text(question["question_text"])
            story.append(Paragraph(f"<b>Enunciado:</b> {q_text}", self.styles["Question"]))

            # Respuesta del estudiante
            student_answer = self._clean_text(question["student_answer"])
            story.append(Paragraph("<b>Tu respuesta:</b>", self.styles["Question"]))
            story.append(Paragraph(student_answer, self.styles["StudentAnswer"]))

            # Retroalimentación de la pregunta
            q_feedback = self._clean_text(question["feedback"])
            story.append(Paragraph("<b>Retroalimentación:</b>", self.styles["Question"]))
            story.append(Paragraph(q_feedback, self.styles["QuestionFeedback"]))

            # Puntos cubiertos y omitidos
            if question.get("key_points_covered") or question.get("key_points_missed"):
                points_data = []

                if question.get("key_points_covered"):
                    points_data.append(["✓ Puntos Cubiertos", ""])
                    for point in question["key_points_covered"]:
                        points_data.append(["", f"• {self._clean_text(point)}"])

                if question.get("key_points_missed"):
                    if points_data:
                        points_data.append(["", ""])  # Espaciador
                    points_data.append(["✗ Puntos Omitidos", ""])
                    for point in question["key_points_missed"]:
                        points_data.append(["", f"• {self._clean_text(point)}"])

                if points_data:
                    points_table = Table(points_data, colWidths=[1.5 * inch, 5 * inch])
                    points_table.setStyle(
                        TableStyle(
                            [
                                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                                ("FONTSIZE", (0, 0), (-1, -1), 9),
                                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0369a1")),
                                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 20),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                                ("TOPPADDING", (0, 0), (-1, -1), 4),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                            ]
                        )
                    )

                    story.append(Spacer(1, 0.1 * inch))
                    story.append(points_table)

            # Línea separadora
            story.append(Spacer(1, 0.1 * inch))
            line_data = [["", "", ""]]
            line_table = Table(line_data, colWidths=[6.5 * inch])
            line_table.setStyle(
                TableStyle(
                    [
                        ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#e2e8f0")),
                    ]
                )
            )
            story.append(line_table)

        # Footer
        story.append(Spacer(1, 0.5 * inch))
        # footer_text = f"<i>Reporte generado por AI Exam Grading System el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}</i>"
        # story.append(Paragraph(footer_text, self.styles['Normal']))

        # Construir PDF
        doc.build(story)
        buffer.seek(0)

        return buffer

    def _clean_text(self, text: str) -> str:
        """Limpia el texto para evitar problemas con caracteres especiales en PDF."""
        if not text:
            return ""

        # Reemplazar caracteres problemáticos
        text = text.replace("&", "&amp;")
        text = text.replace("<", "&lt;")
        text = text.replace(">", "&gt;")
        text = text.replace("\n", "<br/>")

        # Limitar longitud si es muy largo
        if len(text) > 2000:
            text = text[:2000] + "..."

        return text
