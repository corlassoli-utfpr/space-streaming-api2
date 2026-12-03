# Imagem base do Python
FROM python:3.13-slim

# Define o diretório de trabalho
WORKDIR /app

# Copia o arquivo de dependências
COPY requirements.txt .

# Instala as dependências
RUN pip install --no-cache-dir -r requirements.txt

# Copia os arquivos do projeto
COPY . .

# Documenta a porta utilizada pela aplicação
EXPOSE 3000

# Inicia a aplicação com Gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:3000", "--workers", "2", "app:app"]