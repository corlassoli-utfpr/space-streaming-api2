import time
from collections import defaultdict
from functools import wraps # Importa a função wraps do módulo functools, que é usada para preservar as informações da função original ao criar um decorador
from flask import jsonify, request, session

requisicoes_por_ip = defaultdict(list) # Armazena os timestamps das requisições por IP

def rate_limit(limite=10, janela=60): # Recebe limite (número máximo de requisições) e janela (tempo em segundos)
    def decorator(func): # Define o decorador que será aplicado à função original
        @wraps(func) # Decorador que preserva o nome e a documentação da função original
        def verificar_limite(*args, **kwargs):
            ip = request.remote_addr or "desconhecido"
            agora = time.time()

            # Filtra os timestamps das requisições para manter apenas aqueles que estão dentro da janela de tempo especificada
            requisicoes_por_ip[ip] = [ t for t in requisicoes_por_ip[ip] if agora - t < janela ] 

            if len(requisicoes_por_ip[ip]) >= limite: # Verifica se o número de requisições do IP excede o limite permitido
                return jsonify({"erro": "Muitas requisições. Tente novamente em alguns segundos."}), 429

            requisicoes_por_ip[ip].append(agora) # Adiciona o timestamp da requisição atual à lista de timestamps do IP
            return func(*args, **kwargs) # Chama a função original com os argumentos recebidos

        return verificar_limite
    return decorator

def login_required(func):
    @wraps(func) # Decorador que preserva o nome e a documentação da função original
    def verificar_autenticacao(*args, **kwargs): # Recebe os argumentos posicionais e nomeados da função original

        if "usuario_id" not in session: # Verifica se o usuário está autenticado na sessão atual
            return jsonify({
                "erro": "Usuário não autenticado"
            }), 401

        return func(*args, **kwargs) # Chama a função original com os argumentos recebidos, caso o usuário esteja autenticado

    return verificar_autenticacao # Retorna a função decorada, agora verificada
