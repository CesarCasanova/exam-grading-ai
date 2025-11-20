import json

def parse_response_content(response_str: str):
    """
    Parsea el contenido del campo 'response' que puede ser JSON o texto plano.

    Args:
        response_str: String de la respuesta (puede ser JSON escapado)

    Returns:
        Objeto parseado (dict si es JSON, str si es texto plano)
    """
    # Limpiar el string
    cleaned = fix_spanish_escapes(response_str)

    # Intentar parsear como JSON
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Si no es JSON válido, devolver como texto
        return cleaned

def fix_spanish_escapes(text: str) -> str:
    """
    Corrige los caracteres españoles mal escapados.

    Args:
        text: String con escapes problemáticos

    Returns:
        String con caracteres corregidos
    """
    # Caracteres españoles mal escapados
    replacements = {
        r"\é": "é",
        r"\ó": "ó",
        r"\í": "í",
        r"\á": "á",
        r"\ú": "ú",
        r"\ñ": "ñ",
        r"\É": "É",
        r"\Ó": "Ó",
        r"\Í": "Í",
        r"\Á": "Á",
        r"\Ú": "Ú",
        r"\Ñ": "Ñ",
    }

    result = text
    for bad, good in replacements.items():
        result = result.replace(bad, good)

    # Fix Unicode malformado como \\u00fú
    result = result.replace("\\\\\\\\u00fú", "ú")
    result = result.replace("\\\\u00fú", "ú")
    result = result.replace("\\u00fú", "ú")

    return result