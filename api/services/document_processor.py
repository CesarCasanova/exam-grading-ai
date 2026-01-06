from pathlib import Path
import re
from typing import Union

# Para procesar PDFs
try:
    import pypdf
except ImportError:
    pypdf = None

# Para procesar archivos Word
try:
    from docx import Document
except ImportError:
    Document = None


class DocumentProcessor:
    """Procesa documentos PDF y Word para extraer texto."""
    
    def __init__(self):
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Verifica que las dependencias necesarias estén instaladas."""
        if pypdf is None:
            print("Advertencia: pypdf no está instalado. Instala con: pip install pypdf")
        if Document is None:
            print("Advertencia: python-docx no está instalado. Instala con: pip install python-docx")
    
    def extract_text(self, file_path: Union[str, Path]) -> str:
        """
        Extrae texto de un archivo PDF o Word.
        
        Args:
            file_path: Ruta al archivo
            
        Returns:
            Texto extraído del documento
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"El archivo no existe: {file_path}")
        
        extension = file_path.suffix.lower()
        
        if extension == '.pdf':
            return self._extract_from_pdf(file_path)
        elif extension in ['.docx', '.doc']:
            return self._extract_from_word(file_path)
        else:
            raise ValueError(f"Formato de archivo no soportado: {extension}")
    
    def _extract_from_pdf(self, file_path: Path) -> str:
        """Extrae texto de un archivo PDF."""
        if pypdf is None:
            raise ImportError("pypdf no está instalado. Instala con: pip install pypdf")
        
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n\n"
        except Exception as e:
            raise Exception(f"Error extrayendo texto del PDF: {str(e)}")
        
        return self._clean_text(text)
    
    def _extract_from_word(self, file_path: Path) -> str:
        """Extrae texto de un archivo Word."""
        if Document is None:
            raise ImportError("python-docx no está instalado. Instala con: pip install python-docx")
        
        try:
            doc = Document(file_path)
            text = ""
            
            # Extraer texto de párrafos
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # Extraer texto de tablas
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + "\t"
                    text += "\n"
            
        except Exception as e:
            raise Exception(f"Error extrayendo texto del archivo Word: {str(e)}")
        
        return self._clean_text(text)
    
    def _clean_text(self, text: str) -> str:
        """Limpia y normaliza el texto extraído."""
        # Eliminar espacios múltiples
        text = re.sub(r'\s+', ' ', text)
        # Eliminar líneas en blanco múltiples
        text = re.sub(r'\n\s*\n', '\n\n', text)
        # Eliminar comillas dobles
        text = text.replace('"', '')
        # Eliminar espacios al inicio y final
        text = text.strip()
        
        return text
