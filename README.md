# Extrator SIAPE - Consignações

Sistema para extrair dados de consignações de arquivos PDF do SIAPE (Sistema Integrado de Administração de Recursos Humanos).

## 🚀 Instalação

1. Certifique-se de ter Python 3.8+ instalado
2. Execute:
```bash
pip install -r requirements.txt
```

## 💻 Uso

Execute o script:
```bash
python extrair_siape.py
```

O sistema irá:
1. Abrir um dialog para você selecionar o arquivo PDF
2. Processar o PDF automaticamente
3. Gerar dois arquivos:
   - `NOME_PDF_extraido.csv` - Dados extraídos em CSV
   - `NOME_PDF_RESUMO_EXECUCAO.txt` - Relatório completo da execução

## 📊 Dados Extraídos

Para cada empresa consignatária:
- **CNPJ** (14 dígitos)
- **Nome da consignatária**
- **Banco** (3 dígitos)
- **Agência** (4 dígitos sem DV)
- **Conta corrente** (sem zeros à esquerda)
- **Valor líquido**

## ✅ Validação

O sistema valida automaticamente:
- Conferência do valor total
- Extração de todos os campos obrigatórios
- Tratamento de dígitos verificadores alfanuméricos

## 📝 Arquivos

- `extrair_siape.py` - Script principal
- `pdf_extractor.py` - Classe base para leitura de PDF
- `requirements.txt` - Dependências

## ⚠️ Requisitos

- Python 3.8+
- Windows/Linux/MacOS
- Arquivo PDF com texto selecionável (não escaneado)

## 📞 Suporte

Em caso de problemas, consulte o arquivo de relatório `.txt` gerado.

