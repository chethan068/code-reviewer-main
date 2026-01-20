import re

# Keyword dictionaries for ALL major languages
KEYWORDS = {
    'Java': {'if', 'else', 'for', 'while', 'switch', 'case', 'try', 'catch', 'finally', 'throw', 'public', 'void', 'class', 'new', 'return'},
    'Python': {'if', 'else', 'elif', 'for', 'while', 'try', 'except', 'finally', 'def', 'class', 'return', 'raise', 'import', 'with', 'lambda'},
    'JavaScript': {'if', 'else', 'for', 'while', 'switch', 'case', 'try', 'catch', 'function', 'const', 'let', 'var', 'return', 'class', 'import'},
    'TypeScript': {'if', 'else', 'for', 'while', 'switch', 'case', 'try', 'catch', 'function', 'const', 'let', 'var', 'return', 'class', 'interface', 'type'},
    'C': {'if', 'else', 'for', 'while', 'switch', 'case', 'return', 'struct', 'union', 'typedef', 'void', 'int', 'char', 'include'},
    'C++': {'if', 'else', 'for', 'while', 'switch', 'case', 'try', 'catch', 'class', 'public', 'private', 'template', 'namespace', 'new', 'delete'},
    'C#': {'if', 'else', 'for', 'while', 'switch', 'case', 'try', 'catch', 'finally', 'public', 'void', 'class', 'new', 'using', 'namespace'},
    'Go': {'if', 'else', 'for', 'switch', 'case', 'func', 'package', 'import', 'return', 'var', 'type', 'struct', 'go', 'defer', 'chan'},
    'Ruby': {'if', 'else', 'elsif', 'unless', 'while', 'until', 'for', 'def', 'class', 'module', 'return', 'yield', 'begin', 'rescue', 'ensure'},
    'PHP': {'if', 'else', 'elseif', 'while', 'do', 'for', 'foreach', 'switch', 'case', 'function', 'class', 'public', 'private', 'return', 'try', 'catch'},
    'Rust': {'if', 'else', 'match', 'while', 'loop', 'for', 'fn', 'let', 'mut', 'struct', 'enum', 'impl', 'use', 'mod', 'pub', 'return'},
    'Kotlin': {'if', 'else', 'when', 'for', 'while', 'fun', 'val', 'var', 'class', 'object', 'interface', 'package', 'import', 'return', 'try', 'catch'},
    'Swift': {'if', 'else', 'switch', 'case', 'for', 'while', 'func', 'var', 'let', 'class', 'struct', 'enum', 'extension', 'import', 'return', 'guard'},
    'HTML': {'div', 'span', 'p', 'a', 'img', 'script', 'style', 'class', 'id', 'form', 'input', 'button', 'html', 'body', 'head'},
    'CSS': {'color', 'background', 'margin', 'padding', 'font', 'border', 'width', 'height', 'display', 'flex', 'grid'}
}

def extract_features_from_snippet(code_snippet, language="Java"):
    """
    Extracts features from a code snippet, adapting to the specific language.
    """
    if not isinstance(code_snippet, str):
        return [0, 0, 0, 0, 0]

    # Feature 1: Number of lines
    num_lines = len(code_snippet.splitlines())
    
    # Feature 2: Number of characters
    num_chars = len(code_snippet)
    
    # Get the specific keywords for this language (default to Java if unknown)
    lang_keywords = KEYWORDS.get(language, KEYWORDS['Java'])
    
    # Feature 3: Keyword density
    token_pattern = r'\b(' + '|'.join(re.escape(k) for k in lang_keywords) + r')\b'
    keyword_matches = re.findall(token_pattern, code_snippet, re.IGNORECASE)
    keyword_count = len(keyword_matches)

    # Feature 4: Complexity Proxy
    complexity_score = 0
    if language in ['Python', 'Ruby']:
        # Indentation based complexity (Python) or Keyword block complexity (Ruby)
        if language == 'Python':
            complexity_score = code_snippet.count(':') + code_snippet.count('    ')
        else: # Ruby
            complexity_score = code_snippet.count('def ') + code_snippet.count('if ') + code_snippet.count('do |')
    elif language in ['HTML', 'CSS']:
        complexity_score = code_snippet.count('<') + code_snippet.count('{')
    else:
        # C-style languages (Java, C, C++, C#, JS, TS, Go, PHP, Rust, Kotlin, Swift) use braces
        complexity_score = code_snippet.count('{') + code_snippet.count('}') + code_snippet.count(';')

    # Feature 5: Special Characters
    special_chars = sum(1 for char in code_snippet if char in '()[]!=&|<>')

    return [num_lines, num_chars, keyword_count, complexity_score, special_chars]