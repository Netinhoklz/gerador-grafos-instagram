"""
Teste rapido da API HikerAPI
"""
# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests

# Token do HikerAPI
HIKERAPI_TOKEN = "46fz3hmrbdfh0ti4ipx785lrucv228iz"

def test_api():
    """Testa se o token esta funcionando."""
    print("[TEST] Testando conexao com HikerAPI...")
    
    # Testa buscando um perfil conhecido (Instagram oficial)
    url = "https://api.hikerapi.com/v1/user/by/username"
    headers = {
        "accept": "application/json",
        "x-access-key": HIKERAPI_TOKEN
    }
    params = {"username": "instagram"}
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=30)
        
        print(f"[STATUS] Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"[OK] API funcionando!")
            print(f"   Usuario: @{data.get('username')}")
            print(f"   Nome: {data.get('full_name')}")
            print(f"   Seguidores: {data.get('follower_count'):,}")
            print(f"   Seguindo: {data.get('following_count'):,}")
            print(f"   Verificado: {'Sim' if data.get('is_verified') else 'Nao'}")
            return True
        elif response.status_code == 401:
            print("[ERRO] Token invalido ou expirado!")
            print(f"   Resposta: {response.text}")
            return False
        elif response.status_code == 429:
            print("[AVISO] Limite de requisicoes atingido!")
            return False
        else:
            print(f"[AVISO] Erro: {response.text}")
            return False
            
    except Exception as e:
        print(f"[ERRO] Erro de conexao: {e}")
        return False


if __name__ == "__main__":
    test_api()
