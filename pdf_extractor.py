"""
Extrator de dados de PDF para CSV
Lê um arquivo PDF linha a linha e aplica regras personalizadas para extrair dados
"""

import pdfplumber
import csv
from typing import List, Dict, Callable, Any
from pathlib import Path


class PDFExtractor:
    """Classe principal para extrair dados de PDF"""
    
    def __init__(self, pdf_path: str, rules: List[Callable] = None):
        """
        Inicializa o extrator
        
        Args:
            pdf_path: Caminho para o arquivo PDF
            rules: Lista de funções que aplicam regras de extração
        """
        self.pdf_path = pdf_path
        self.rules = rules or []
        self.extracted_data = []
    
    def read_pdf(self) -> List[str]:
        """
        Lê o PDF e retorna uma lista com todas as linhas do texto
        
        Returns:
            Lista de strings com cada linha do PDF
        """
        lines = []
        
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        page_lines = page_text.split('\n')
                        lines.extend([line.strip() for line in page_lines if line.strip()])
        
        except Exception as e:
            print(f"Erro ao ler o PDF: {e}")
            return []
        
        return lines
    
    def add_rule(self, rule: Callable):
        """
        Adiciona uma regra customizada para extração
        
        Args:
            rule: Função que recebe uma linha e retorna dict ou None
        """
        self.rules.append(rule)
    
    def extract_with_rules(self, lines: List[str]) -> List[Dict[str, Any]]:
        """
        Aplica as regras de extração nas linhas do PDF
        
        Args:
            lines: Lista de linhas do PDF
            
        Returns:
            Lista de dicionários com dados extraídos
        """
        extracted = []
        
        for i, line in enumerate(lines):
            for rule in self.rules:
                result = rule(line, i, lines)  # Passa linha, índice e contexto
                if result:
                    extracted.append(result)
                    break  # Se uma regra funcionou, não tenta outras
        
        return extracted
    
    def save_to_csv(self, output_path: str, data: List[Dict[str, Any]]):
        """
        Salva dados extraídos em arquivo CSV
        
        Args:
            output_path: Caminho para salvar o CSV
            data: Lista de dicionários com os dados
        """
        if not data:
            print("Nenhum dado para salvar")
            return
        
        # Pega todas as chaves únicas de todos os dicionários preservando ordem desejada
        fieldnames_set = set()
        for item in data:
            fieldnames_set.update(item.keys())

        # Ordem padrão preferencial para os relatórios SIAPE
        ordem_preferencial = [
            "cnpj",
            "banco",
            "agencia",
            "conta",
            "nome_consignataria",
            "valor_liquido",
        ]

        fieldnames = [col for col in ordem_preferencial if col in fieldnames_set]
        # Inclui demais colunas, se houver, ordenadas alfabeticamente
        extras = sorted(fieldnames_set.difference(fieldnames))
        fieldnames.extend(extras)
        
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(
                    csvfile,
                    fieldnames=fieldnames,
                    delimiter=',',
                    lineterminator='\n'
                )
                writer.writeheader()
                writer.writerows(data)
            
            print(f"Arquivo CSV salvo em: {output_path}")
            print(f"Total de registros: {len(data)}")
            if not output_path.exists():
                print(f"[ATENCAO] Arquivo {output_path} nao foi encontrado apos a gravacao. Verifique permissoes de escrita.")
        
        except Exception as e:
            print(f"Erro ao salvar CSV: {e}")
    
    def process(self, output_path: str = None):
        """
        Processa o PDF completo: lê, extrai dados e salva CSV
        
        Args:
            output_path: Caminho para salvar o CSV (opcional)
        """
        print(f"Processando PDF: {self.pdf_path}")
        
        # Lê o PDF
        lines = self.read_pdf()
        print(f"Total de linhas lidas: {len(lines)}")
        
        # Extrai dados
        data = self.extract_with_rules(lines)
        self.extracted_data = data
        
        # Salva CSV se especificado
        if output_path:
            self.save_to_csv(output_path, data)
        
        return data


# Exemplos de regras de extração
def exemplo_regra_tabela(line: str, index: int, all_lines: List[str]) -> Dict[str, Any] | None:
    """
    Exemplo de regra: extrai linhas que parecem ser de uma tabela
    Detecta padrões como: texto | texto | número
    
    Modifique esta função conforme suas necessidades
    """
    # Procura por separadores comuns de tabela
    if '|' in line:
        parts = [p.strip() for p in line.split('|')]
        if len(parts) >= 3:
            return {
                'tipo': 'tabela',
                'coluna1': parts[0],
                'coluna2': parts[1],
                'coluna3': parts[2] if len(parts) > 2 else ''
            }
    
    return None


def exemplo_regra_datas(line: str, index: int, all_lines: List[str]) -> Dict[str, Any] | None:
    """
    Exemplo de regra: extrai linhas que contêm datas
    """
    import re
    
    # Padrões de data
    date_patterns = [
        r'\d{2}/\d{2}/\d{4}',
        r'\d{2}-\d{2}-\d{4}',
        r'\d{2}\.\d{2}\.\d{4}'
    ]
    
    for pattern in date_patterns:
        if re.search(pattern, line):
            return {
                'tipo': 'data',
                'linha_completa': line,
                'numero_linha': index + 1
            }
    
    return None


def exemplo_regra_valores(line: str, index: int, all_lines: List[str]) -> Dict[str, Any] | None:
    """
    Exemplo de regra: extrai linhas com valores monetários
    """
    import re
    
    # Procura por padrões de moeda (R$ seguido de número)
    pattern = r'R\$\s*[\d\.]+,\d{2}'
    match = re.search(pattern, line)
    
    if match:
        return {
            'tipo': 'valor_monetario',
            'valor': match.group(),
            'linha_completa': line,
            'numero_linha': index + 1
        }
    
    return None


# Função principal de exemplo
def main():
    """Função de exemplo mostrando como usar o extrator"""
    
    # Caminho do PDF (ajuste conforme necessário)
    pdf_path = "exemplo.pdf"
    csv_path = "dados_extraidos.csv"
    
    # Verifica se o arquivo existe
    if not Path(pdf_path).exists():
        print(f"Erro: Arquivo '{pdf_path}' não encontrado")
        print("Por favor, coloque um arquivo PDF na mesma pasta e renomeie para 'exemplo.pdf'")
        return
    
    # Cria o extrator
    extractor = PDFExtractor(pdf_path)
    
    # Adiciona regras customizadas
    # Descomente as regras que você quer usar
    # extractor.add_rule(exemplo_regra_tabela)
    # extractor.add_rule(exemplo_regra_datas)
    # extractor.add_rule(exemplo_regra_valores)
    
    # Processa o PDF
    data = extractor.process(output_path=csv_path)
    
    # Mostra preview dos dados
    if data:
        print("\nPreview dos dados extraídos:")
        for i, item in enumerate(data[:5]):
            print(f"  {i+1}. {item}")
        if len(data) > 5:
            print(f"  ... e mais {len(data) - 5} registros")


if __name__ == "__main__":
    main()

