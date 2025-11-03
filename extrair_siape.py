"""
Extrator específico para relatório SIAPE de Consignações
Extrai dados de empresas consignatárias e gera CSV
"""

import re
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from pdf_extractor import PDFExtractor
from typing import List, Dict, Any
from decimal import Decimal

# Para Windows, usa tkinter para dialog de seleção de arquivo
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
    GUI_DISPONIVEL = True
except ImportError:
    GUI_DISPONIVEL = False


class RelatorioLogger:
    """Logger que salva mensagens no console e em arquivo de relatório"""
    
    def __init__(self, nome_arquivo_relatorio: str = None):
        """
        Inicializa o logger
        
        Args:
            nome_arquivo_relatorio: Nome do arquivo de relatório (opcional)
        """
        self.mensagens = []
        self.nome_arquivo = nome_arquivo_relatorio
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Adiciona header do relatório
        self.mensagens.append("="*80)
        self.mensagens.append("EXTRATOR SIAPE - RELATORIO DE EXECUCAO")
        self.mensagens.append("="*80)
        self.mensagens.append(f"Data/Hora: {self.timestamp}")
        self.mensagens.append("")
    
    def log(self, mensagem: str, nivel: str = "INFO"):
        """
        Adiciona uma mensagem ao log
        
        Args:
            mensagem: Mensagem a ser registrada
            nivel: Nível da mensagem (INFO, OK, ATENCAO, ERRO)
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        prefixo = f"[{timestamp}] [{nivel}]"
        msg_formatada = f"{prefixo} {mensagem}"
        
        # Adiciona ao buffer
        self.mensagens.append(msg_formatada)
        
        # Imprime no console
        print(msg_formatada)
    
    def salvar(self):
        """Salva o relatório em arquivo"""
        if not self.nome_arquivo:
            return
        
        try:
            # Garante que o diretório existe
            diretorio = os.path.dirname(self.nome_arquivo)
            if diretorio and not os.path.exists(diretorio):
                os.makedirs(diretorio, exist_ok=True)
            
            # Salva o arquivo
            with open(self.nome_arquivo, 'w', encoding='utf-8') as f:
                f.write('\n'.join(self.mensagens))
                f.write('\n\n' + "="*80 + '\n')
                f.write('Relatorio salvo com sucesso!\n')
                f.write('='*80 + '\n')
            
            self.log(f"Relatorio salvo em: {self.nome_arquivo}", "OK")
            if not os.path.exists(self.nome_arquivo):
                self.log(f"Relatorio nao encontrado apos salvar: {self.nome_arquivo}", "ATENCAO")
        except Exception as e:
            print(f"[ERRO] Falha ao salvar relatorio: {e}")


def aguardar_saida(mensagem: str = "Processamento concluído. Clique em OK ou aguarde...",
                   delay_segundos: int = 3):
    """Tenta aguardar interação do usuário sem falhar em ambientes sem stdin."""
    # Tenta exibir messagebox se GUI disponível
    if GUI_DISPONIVEL:
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo("Extrator SIAPE", mensagem)
            root.destroy()
            return
        except Exception:
            pass
    # Fallback: tenta input se houver stdin válido
    try:
        if sys.stdin and hasattr(sys.stdin, "isatty") and sys.stdin.isatty():
            input("Pressione ENTER para sair...")
        else:
            time.sleep(delay_segundos)
    except (EOFError, KeyboardInterrupt, RuntimeError):
        time.sleep(delay_segundos)


def selecionar_arquivo_pdf() -> str:
    """
    Abre um dialog para selecionar arquivo PDF
    
    Returns:
        Caminho do arquivo selecionado ou None
    """
    if not GUI_DISPONIVEL:
        # Se não tem GUI, usa input do console
        caminho = input("Digite o caminho completo do arquivo PDF: ").strip()
        if os.path.exists(caminho):
            return caminho
        else:
            print("[ERRO] Arquivo nao encontrado!")
            return None
    
    # Cria janela invisível
    root = tk.Tk()
    root.withdraw()  # Esconde a janela principal
    
    # Abre dialog
    arquivo = filedialog.askopenfilename(
        title="Selecione o arquivo PDF do SIAPE",
        filetypes=[("Arquivos PDF", "*.pdf"), ("Todos os arquivos", "*.*")]
    )
    
    root.destroy()  # Fecha a janela
    
    return arquivo if arquivo else None


def extrair_valor_total_liquido(lines: List[str]) -> float:
    """
    Extrai o VALOR LÍQUIDO total da primeira página
    
    Args:
        lines: Lista de todas as linhas do PDF
        
    Returns:
        Valor líquido total como float
    """
    
    # Procura pela linha com VALOR LÍQUIDO na primeira página
    pattern = r'VALOR LIQUIDO[\.: ]+: ([\d\.]+,\d{2})'
    
    for line in lines[:50]:  # Primeira página geralmente tem menos de 50 linhas
        match = re.search(pattern, line)
        if match:
            valor_str = match.group(1)
            # Remove pontos de milhar e converte vírgula para ponto
            valor_str = valor_str.replace('.', '').replace(',', '.')
            return float(valor_str)
    
    return 0.0


def limpar_cnpj(cnpj_cpf: str) -> str:
    """
    Remove pontos e traços do CNPJ/CPF, deixando apenas dígitos
    
    Args:
        cnpj_cpf: CNPJ/CPF com formatação
        
    Returns:
        CNPJ/CPF apenas com 14 dígitos (ou menos se CPF)
    """
    # Remove tudo que não é dígito
    limpo = re.sub(r'\D', '', cnpj_cpf)
    
    # Garante que seja CNPJ (14 dígitos)
    if len(limpo) > 14:
        return limpo[:14]
    
    return limpo


def extrair_banco_conta(linha_bancaria: str) -> tuple:
    """
    Extrai banco (3 dígitos) e agência (4 dígitos sem DV) de uma linha bancária
    
    Padrão esperado: BANCO/AGENCIA/C.CORRENTE
    Exemplo: 001/008630/0006009210271
             001/016071/0000997385650
             001/03608X/0000001542761 (DV pode ser alfanumérico)
    
    Args:
        linha_bancaria: Linha com dados bancários
        
    Returns:
        Tupla (banco, agencia, conta)
        banco: 3 dígitos
        agencia: 4 dígitos (sem o dígito verificador)
        conta: todos os dígitos sem zeros à esquerda
    """
    
    # Padrão: XXX/XXXXXX/X... (pode ter X no DV)
    # Aceita dígitos e X nas agências e contas
    match = re.match(r'(\d{3})/([\dX]+)/([\dX]+)', linha_bancaria)
    
    if not match:
        return None, None, None
    
    banco = match.group(1)  # 3 dígitos
    
    # Agência: pega os últimos 4 dígitos ANTES do DV
    agencia_completa = match.group(2)
    if len(agencia_completa) >= 5:
        # Agência tem padrão XXXX DV (5+ caracteres)
        # Exemplo: 008630 tem DV=0, agência=0863
        # Exemplo: 03608X tem DV=8X, agência=0360
        # Remove o DV (último caractere, pode ser X)
        agencia = agencia_completa[:-1]
        # Pega os últimos 4 caracteres (que devem ser dígitos)
        agencia = agencia[-4:] if len(agencia) >= 4 else agencia
    else:
        agencia = agencia_completa
    
    # Conta: remove zeros à esquerda, mantém X se houver
    conta = match.group(3).lstrip('0')
    # Se o X está no meio/fim, mantém ele; se tudo era zero, mantém pelo menos um
    if not conta or (len(conta) == 1 and conta == 'X'):
        conta = '0'
    
    return banco, agencia, conta


def extrair_valor_liquido_empresa(linha_valor: str) -> float:
    """
    Extrai valor líquido de uma linha (sem UF)
    
    Args:
        linha_valor: Linha contendo apenas o valor
        
    Returns:
        Valor como float ou 0.0 se não encontrado
    """
    
    # Procura por padrão de valor monetário: dígitos, vírgula, 2 dígitos
    match = re.search(r'(\d{1,3}(?:\.\d{3})*,\d{2})', linha_valor)
    
    if match:
        valor_str = match.group(1)
        # Remove pontos de milhar e converte vírgula para ponto
        valor_str = valor_str.replace('.', '').replace(',', '.')
        return float(valor_str)
    
    return 0.0


def regra_extrair_consignataria(line: str, index: int, all_lines: List[str]) -> Dict[str, Any] | None:
    """
    Regra principal para extrair dados de uma consignatária
    
    Detecta o padrão que começa com ponto "." e extrai todos os dados
    da empresa até encontrar o próximo ponto
    
    Args:
        line: Linha atual do PDF
        index: Índice da linha
        all_lines: Todas as linhas do PDF
        
    Returns:
        Dicionário com dados extraídos ou None
    """
    
    # Se não é uma linha com ponto, não é empresa
    if not line.strip() == '.':
        return None
    
    # Esta linha tem o ponto, agora vamos procurar para trás
    # os dados da empresa
    
    resultado = {
        'cnpj': '',
        'nome_consignataria': '',
        'banco': '',
        'agencia': '',
        'conta': '',
        'valor_liquido': 0.0
    }
    
    # Procura os dados nas 4 linhas anteriores
    # (linha do valor líquido é a anterior ao ponto)
    
    # Índice da linha com o valor líquido da empresa (antecede o ponto)
    idx_valor_empresa = index - 1
    
    # Linha com UF e valor líquido da empresa
    if idx_valor_empresa >= 0:
        linha_valor_empresa = all_lines[idx_valor_empresa]
        # A linha pode ter 2 formatos:
        # 1. UF VALOR (ex: DF 3.772.391,15)
        # 2. Apenas VALOR (ex: 994,10)
        
        # Extrai o valor (último número na linha)
        match_valor = re.search(r'(\d{1,3}(?:\.\d{3})*,\d{2})$', linha_valor_empresa)
        if match_valor:
            valor_str = match_valor.group(1).replace('.', '').replace(',', '.')
            resultado['valor_liquido'] = float(valor_str)
    
    # Procura linha bancária (é a anterior ao valor líquido)
    idx_bancaria = idx_valor_empresa - 1
    if idx_bancaria >= 0:
        linha_bancaria = all_lines[idx_bancaria]
        banco, agencia, conta = extrair_banco_conta(linha_bancaria)
        resultado['banco'] = banco if banco else ''
        resultado['agencia'] = agencia if agencia else ''
        resultado['conta'] = conta if conta else ''
    
    # Procura linha de rubrica (duas linhas antes do ponto)
    # Esta linha pode não ter dados bancários se for só valor
    idx_rubrica = idx_valor_empresa - 1
    if idx_rubrica >= 0 and len(all_lines[idx_rubrica].split('/')) < 2:
        idx_rubrica -= 1
    
    # Procura linha da consignatária (primeira linha com CNPJ)
    # Precisamos ir mais para trás procurando por CNPJ
    for i in range(idx_rubrica, max(0, idx_rubrica - 10), -1):
        linha_consignataria = all_lines[i]
        
        # Detecta linha com CNPJ/CPF no início
        # Padrão: XX.XXX.XXX/XXXX-XX
        match_cnpj = re.match(r'^(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})\s+(.+?)\s+(\d+)', linha_consignataria)
        
        if match_cnpj:
            cnpj_formatado = match_cnpj.group(1)
            resultado['cnpj'] = limpar_cnpj(cnpj_formatado)
            # Pega o nome (pode ter vários espaços)
            nome_completo = match_cnpj.group(2).strip()
            # Remove espaços múltiplos
            nome_completo = re.sub(r'\s+', ' ', nome_completo)
            resultado['nome_consignataria'] = nome_completo
            break
    
    # Só retorna se conseguiu extrair pelo menos o CNPJ
    if resultado['cnpj']:
        return resultado
    
    return None


def processar_relatorio_siape(pdf_path: str, csv_path: str = "consignacoes_extraidas.csv", logger: RelatorioLogger = None):
    """
    Função principal para processar o relatório SIAPE
    
    Args:
        pdf_path: Caminho do arquivo PDF
        csv_path: Caminho onde salvar o CSV
        logger: Instância do RelatorioLogger para registros
        
    Returns:
        Tupla (dados_extraidos, valor_total_esperado, valor_total_calculado)
    """
    
    if logger is None:
        # Se não tem logger, cria um temporário
        logger = RelatorioLogger()
    
    logger.log(f"Iniciando processamento do arquivo: {pdf_path}")
    
    try:
        # Cria o extrator
        extractor = PDFExtractor(pdf_path)
        
        # Lê o PDF
        logger.log("Lendo arquivo PDF...")
        lines = extractor.read_pdf()
        
        # Extrai valor total líquido da primeira página
        valor_total_esperado = extrair_valor_total_liquido(lines)
        
        logger.log(f"Valor Liquido Total esperado (primeira pagina): R$ {valor_total_esperado:,.2f}")
        logger.log(f"Total de linhas no PDF: {len(lines)}")
        
        # Adiciona a regra de extração
        logger.log("Aplicando regras de extracao...")
        extractor.add_rule(regra_extrair_consignataria)
        
        # Extrai os dados
        dados = extractor.extract_with_rules(lines)
        
        # Calcula o valor total dos dados extraídos
        valor_total_calculado = sum(item.get('valor_liquido', 0) for item in dados)
        
        # Mostra estatísticas
        logger.log(f"Empresas extraidas: {len(dados)}", "OK")
        logger.log(f"Valor Liquido calculado (soma das empresas): R$ {valor_total_calculado:,.2f}", "OK")
        
        # Compara valores
        diferenca = abs(valor_total_esperado - valor_total_calculado)
        if diferenca < 0.01:  # Tolerância de centavos
            logger.log("Valores conferem! A soma das empresas bate com o total.", "OK")
        else:
            logger.log(f"Diferenca encontrada: R$ {diferenca:,.2f}", "ATENCAO")
            logger.log(f"   Esperado: R$ {valor_total_esperado:,.2f}", "ATENCAO")
            logger.log(f"   Calculado: R$ {valor_total_calculado:,.2f}", "ATENCAO")
        
        # Salva CSV
        if csv_path:
            logger.log(f"Salvando arquivo CSV: {csv_path}")
            extractor.save_to_csv(csv_path, dados)
            if os.path.exists(csv_path):
                logger.log(f"Arquivo CSV salvo com sucesso!", "OK")
            else:
                logger.log(f"Nao foi possivel localizar o CSV salvo em {csv_path}", "ATENCAO")
        
        logger.log("Processamento concluido com sucesso!", "OK")
        
        return dados, valor_total_esperado, valor_total_calculado
    
    except Exception as e:
        logger.log(f"Erro durante processamento: {str(e)}", "ERRO")
        raise


def main():
    """Função principal"""
    
    print("="*80)
    print("EXTRATOR SIAPE - EXTRACAO DE CONSIGNACOES")
    print("="*80)
    print()
    
    # Seleciona arquivo PDF
    pdf_path = selecionar_arquivo_pdf()
    
    if not pdf_path:
        print("\n[ERRO] Nenhum arquivo selecionado. Encerrando...")
        aguardar_saida("Nenhum arquivo selecionado. Clique em OK para encerrar.")
        return
    
    print(f"\n[INFO] Arquivo selecionado: {pdf_path}")
    
    # Define nome dos arquivos de saída baseado no PDF selecionado
    pdf_dir = os.path.dirname(pdf_path)
    pdf_name = Path(pdf_path).stem  # Nome sem extensão
    
    # Se estiver na mesma pasta do PDF, cria na mesma pasta
    csv_path = os.path.join(pdf_dir, f"{pdf_name}_extraido.csv")
    relatorio_path = os.path.join(pdf_dir, f"{pdf_name}_RESUMO_EXECUCAO.txt")
    
    print(f"[INFO] Arquivo CSV sera salvo em: {csv_path}")
    print(f"[INFO] Relatorio sera salvo em: {relatorio_path}")
    print()
    
    # Cria logger com nome do arquivo de relatório
    logger = RelatorioLogger(relatorio_path)
    logger.log(f"Arquivo PDF selecionado: {os.path.basename(pdf_path)}")
    logger.log(f"Diretorio: {os.path.dirname(pdf_path)}")
    
    try:
        # Processa o PDF
        dados, valor_esperado, valor_calculado = processar_relatorio_siape(
            pdf_path, 
            csv_path,
            logger
        )
        
        # Salva relatório
        logger.salvar()
        if not os.path.exists(relatorio_path):
            logger.log(f"Relatorio nao encontrado apos salvar: {relatorio_path}", "ATENCAO")
        else:
            logger.log(f"Relatorio confirmado em: {relatorio_path}", "OK")
        
        print("\n" + "="*80)
        print("[OK] Processamento concluido com sucesso!")
        print("="*80)
        print(f"\nArquivos gerados:")
        print(f"  - CSV: {csv_path}")
        print(f"  - Relatorio: {relatorio_path}")
        print()
        
    except Exception as e:
        logger.log(f"Falha no processamento: {str(e)}", "ERRO")
        logger.salvar()
        print(f"\n[ERRO] Falha no processamento: {str(e)}")
        print()
    
    # Pausa para o usuário ver os resultados (opcional)
    aguardar_saida()


if __name__ == "__main__":
    main()

