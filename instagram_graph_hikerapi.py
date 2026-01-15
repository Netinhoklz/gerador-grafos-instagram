"""
Instagram Graph Generator usando HikerAPI
==========================================

Este script gera um grafo da rede social do Instagram a partir de um perfil central,
usando a API do HikerAPI para coletar dados de seguidores e seguidos.

AVISO: Use este script apenas para fins educacionais e de pesquisa.

Autor: Gerador de Grafos Instagram
"""

import os
import sys
import json
import time
import random
import logging
import requests
from datetime import datetime
from pathlib import Path
from typing import Set, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import deque
import pickle

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('instagram_graph.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class UserNode:
    """Representa um nó (usuário) no grafo."""
    username: str
    user_id: Optional[str] = None
    full_name: Optional[str] = None
    is_private: bool = False
    is_verified: bool = False
    followers_count: int = 0
    following_count: int = 0
    collected: bool = False
    depth: int = 0
    followers: List[str] = field(default_factory=list)
    following: List[str] = field(default_factory=list)


@dataclass
class GraphConfig:
    """Configurações do gerador de grafos."""
    # Token da API HikerAPI
    hikerapi_token: str = ""
    
    # Configurações de profundidade
    max_depth: int = 2  # Profundidade máxima de busca (recomendado: 1-2)
    max_followers_per_user: int = 50  # Limite de seguidores por usuário
    max_following_per_user: int = 50  # Limite de seguidos por usuário
    max_total_users: int = 200  # Máximo de usuários no grafo
    
    # Configurações anti-bloqueio (ainda importante mesmo com API)
    min_delay_between_requests: float = 1.0  # Delay mínimo entre requisições (segundos)
    max_delay_between_requests: float = 3.0  # Delay máximo entre requisições
    
    # Configurações de saída
    output_dir: str = "./output"
    save_intermediate: bool = True  # Salvar progresso intermediário


class HikerAPIClient:
    """Cliente para a API HikerAPI."""
    
    BASE_URL = "https://api.hikerapi.com"
    
    def __init__(self, token: str, config: GraphConfig):
        self.token = token
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({
            "accept": "application/json",
            "x-access-key": token
        })
        self.request_count = 0
        
    def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Faz uma requisição à API."""
        try:
            # Delay entre requisições
            delay = random.uniform(
                self.config.min_delay_between_requests,
                self.config.max_delay_between_requests
            )
            time.sleep(delay)
            
            url = f"{self.BASE_URL}{endpoint}"
            
            logger.debug(f"🔍 Requisição: {endpoint}")
            
            response = self.session.get(url, params=params, timeout=30)
            self.request_count += 1
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:
                logger.warning("⚠️ Rate limit atingido. Aguardando 60 segundos...")
                time.sleep(60)
                return self._make_request(endpoint, params)
            elif response.status_code == 401:
                logger.error("❌ Token inválido ou expirado!")
                return None
            else:
                logger.warning(f"⚠️ Erro na API: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            logger.error("❌ Timeout na requisição")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Erro na requisição: {e}")
            return None
    
    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """Obtém informações de um usuário pelo username."""
        result = self._make_request("/v1/user/by/username", {"username": username})
        if result:
            logger.info(f"✅ Usuário @{username} encontrado (ID: {result.get('pk')})")
        return result
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Obtém informações de um usuário pelo ID."""
        return self._make_request("/v1/user/by/id", {"id": user_id})
    
    def get_followers(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Obtém a lista de seguidores de um usuário usando o endpoint GQL com paginação."""
        all_followers = []
        end_cursor = None
        
        while len(all_followers) < limit:
            params = {"user_id": user_id}
            if end_cursor:
                params["end_cursor"] = end_cursor
            
            # Usa o endpoint GQL que suporta paginação corretamente
            result = self._make_request("/gql/user/followers/chunk", params)
            
            if not result:
                break
            
            # A resposta é uma lista: [lista_de_usuarios, end_cursor]
            if isinstance(result, list) and len(result) >= 2:
                users = result[0] if isinstance(result[0], list) else []
                end_cursor = result[1]  # end_cursor para próxima página
            elif isinstance(result, list) and len(result) == 1:
                users = result[0] if isinstance(result[0], list) else result
                end_cursor = None
            else:
                users = []
                end_cursor = None
            
            if not users:
                break
            
            all_followers.extend(users)
            logger.info(f"   ... coletados {len(all_followers)} seguidores até agora")
            
            # Verifica se há mais páginas
            if not end_cursor:
                break
            
            # Limita ao máximo solicitado
            if len(all_followers) >= limit:
                all_followers = all_followers[:limit]
                break
        
        logger.info(f"✅ Obtidos {len(all_followers)} seguidores no total")
        return all_followers
    
    def get_following(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Obtém a lista de usuários que o usuário segue usando o endpoint GQL com paginação."""
        all_following = []
        end_cursor = None
        
        while len(all_following) < limit:
            params = {"user_id": user_id}
            if end_cursor:
                params["end_cursor"] = end_cursor
            
            # Usa o endpoint GQL que suporta paginação corretamente
            result = self._make_request("/gql/user/following/chunk", params)
            
            if not result:
                break
            
            # A resposta é uma lista: [lista_de_usuarios, end_cursor]
            if isinstance(result, list) and len(result) >= 2:
                users = result[0] if isinstance(result[0], list) else []
                end_cursor = result[1]  # end_cursor para próxima página
            elif isinstance(result, list) and len(result) == 1:
                users = result[0] if isinstance(result[0], list) else result
                end_cursor = None
            else:
                users = []
                end_cursor = None
            
            if not users:
                break
            
            all_following.extend(users)
            logger.info(f"   ... coletados {len(all_following)} seguidos até agora")
            
            # Verifica se há mais páginas
            if not end_cursor:
                break
            
            # Limita ao máximo solicitado
            if len(all_following) >= limit:
                all_following = all_following[:limit]
                break
        
        logger.info(f"✅ Obtidos {len(all_following)} seguidos no total")
        return all_following


class InstagramGraphGenerator:
    """Gerador principal do grafo do Instagram usando HikerAPI."""
    
    def __init__(self, config: GraphConfig):
        self.config = config
        self.graph: Dict[str, UserNode] = {}
        self.edges: List[Tuple[str, str, str]] = []  # (from, to, type)
        self.visited: Set[str] = set()
        self.queue: deque = deque()
        self.api_client: Optional[HikerAPIClient] = None
        self.user_id_cache: Dict[str, str] = {}  # username -> user_id
        
        # Cria diretório de saída
        Path(config.output_dir).mkdir(parents=True, exist_ok=True)
    
    def initialize_api(self):
        """Inicializa o cliente da API."""
        if not self.config.hikerapi_token:
            raise ValueError("Token do HikerAPI não configurado!")
        
        self.api_client = HikerAPIClient(self.config.hikerapi_token, self.config)
        logger.info("✅ API HikerAPI inicializada com sucesso!")
    
    def get_user_id(self, username: str) -> Optional[str]:
        """Obtém o ID de um usuário (com cache)."""
        if username in self.user_id_cache:
            return self.user_id_cache[username]
        
        user_info = self.api_client.get_user_by_username(username)
        if user_info:
            user_id = str(user_info.get("pk"))
            self.user_id_cache[username] = user_id
            
            # Atualiza informações do nó se existir
            if username in self.graph:
                node = self.graph[username]
                node.user_id = user_id
                node.full_name = user_info.get("full_name", "")
                node.is_private = user_info.get("is_private", False)
                node.is_verified = user_info.get("is_verified", False)
                node.followers_count = user_info.get("follower_count", 0)
                node.following_count = user_info.get("following_count", 0)
            
            return user_id
        return None
    
    def add_user(self, username: str, depth: int = 0, user_data: Dict = None) -> UserNode:
        """Adiciona um usuário ao grafo."""
        if username not in self.graph:
            node = UserNode(username=username, depth=depth)
            
            if user_data:
                node.user_id = str(user_data.get("pk", ""))
                node.full_name = user_data.get("full_name", "")
                node.is_private = user_data.get("is_private", False)
                node.is_verified = user_data.get("is_verified", False)
                
                # Cache o ID
                if node.user_id:
                    self.user_id_cache[username] = node.user_id
            
            self.graph[username] = node
            logger.debug(f"➕ Usuário adicionado: @{username} (profundidade: {depth})")
        
        return self.graph[username]
    
    def add_edge(self, from_user: str, to_user: str, edge_type: str):
        """Adiciona uma aresta (conexão) ao grafo."""
        edge = (from_user, to_user, edge_type)
        if edge not in self.edges:
            self.edges.append(edge)
            logger.debug(f"🔗 Conexão: @{from_user} -> @{to_user} ({edge_type})")
    
    def collect_user_connections(self, username: str, depth: int):
        """Coleta as conexões (seguidores/seguidos) de um usuário."""
        if not self.api_client:
            raise RuntimeError("API não inicializada!")
        
        if depth > self.config.max_depth:
            logger.info(f"⛔ Profundidade máxima atingida para @{username}")
            return
        
        if len(self.graph) >= self.config.max_total_users:
            logger.warning(f"⚠️ Limite máximo de usuários atingido ({self.config.max_total_users})")
            return
        
        user = self.add_user(username, depth)
        
        if user.collected:
            logger.info(f"⏭️ @{username} já foi coletado")
            return
        
        # Obtém o ID do usuário
        user_id = self.get_user_id(username)
        if not user_id:
            logger.warning(f"⚠️ Não foi possível obter ID de @{username}")
            return
        
        # Verifica se é perfil privado
        if user.is_private:
            logger.warning(f"🔒 @{username} é um perfil privado. Pulando...")
            user.collected = True
            self.visited.add(username)
            return
        
        logger.info(f"\n{'='*50}")
        logger.info(f"📊 Coletando dados de @{username} (profundidade: {depth})")
        logger.info(f"   Seguidores: {user.followers_count} | Seguindo: {user.following_count}")
        logger.info(f"{'='*50}")
        
        try:
            # Coleta seguidores
            logger.info(f"👥 Buscando seguidores de @{username}...")
            followers_data = self.api_client.get_followers(
                user_id, 
                self.config.max_followers_per_user
            )
            
            for follower_data in followers_data:
                follower_username = follower_data.get("username", "")
                if not follower_username:
                    continue
                
                user.followers.append(follower_username)
                
                # Adiciona seguidor ao grafo
                follower_node = self.add_user(
                    follower_username, 
                    depth + 1, 
                    follower_data
                )
                
                # Aresta: follower -> username (segue)
                self.add_edge(follower_username, username, "follows")
                
                # Adiciona à fila se não foi visitado e está dentro do limite de profundidade
                if (follower_username not in self.visited and 
                    depth + 1 <= self.config.max_depth and
                    len(self.graph) < self.config.max_total_users):
                    self.queue.append((follower_username, depth + 1))
            
            # Coleta seguidos
            logger.info(f"👤 Buscando quem @{username} segue...")
            following_data = self.api_client.get_following(
                user_id, 
                self.config.max_following_per_user
            )
            
            for followed_data in following_data:
                followed_username = followed_data.get("username", "")
                if not followed_username:
                    continue
                
                user.following.append(followed_username)
                
                # Adiciona seguido ao grafo
                followed_node = self.add_user(
                    followed_username, 
                    depth + 1, 
                    followed_data
                )
                
                # Aresta: username -> followed (segue)
                self.add_edge(username, followed_username, "follows")
                
                # Adiciona à fila se não foi visitado
                if (followed_username not in self.visited and 
                    depth + 1 <= self.config.max_depth and
                    len(self.graph) < self.config.max_total_users):
                    self.queue.append((followed_username, depth + 1))
            
            user.collected = True
            self.visited.add(username)
            
            # Salva progresso intermediário
            if self.config.save_intermediate:
                self.save_progress()
            
            logger.info(f"✅ @{username}: {len(user.followers)} seguidores, {len(user.following)} seguindo")
            logger.info(f"📈 Progresso: {len(self.graph)} nós, {len(self.edges)} arestas")
            logger.info(f"📊 Requisições API: {self.api_client.request_count}")
            
        except Exception as e:
            logger.error(f"❌ Erro ao coletar dados de @{username}: {e}")
    
    def generate_graph(self, seed_username: str):
        """Gera o grafo a partir de um usuário semente."""
        logger.info(f"\n{'#'*60}")
        logger.info(f"🚀 Iniciando geração do grafo a partir de @{seed_username}")
        logger.info(f"{'#'*60}\n")
        
        start_time = datetime.now()
        
        # Adiciona o usuário semente
        self.queue.append((seed_username, 0))
        
        while self.queue and len(self.graph) < self.config.max_total_users:
            username, depth = self.queue.popleft()
            
            if username in self.visited:
                continue
            
            self.collect_user_connections(username, depth)
        
        elapsed_time = datetime.now() - start_time
        
        logger.info(f"\n{'#'*60}")
        logger.info(f"🎉 Grafo gerado com sucesso!")
        logger.info(f"📊 Total de nós: {len(self.graph)}")
        logger.info(f"🔗 Total de arestas: {len(self.edges)}")
        logger.info(f"📡 Requisições API: {self.api_client.request_count}")
        logger.info(f"⏱️ Tempo total: {elapsed_time}")
        logger.info(f"{'#'*60}\n")
    
    def save_progress(self):
        """Salva o progresso atual."""
        progress_file = Path(self.config.output_dir) / "progress.pkl"
        with open(progress_file, 'wb') as f:
            pickle.dump({
                'graph': self.graph,
                'edges': self.edges,
                'visited': self.visited,
                'queue': list(self.queue),
                'user_id_cache': self.user_id_cache
            }, f)
        logger.debug(f"💾 Progresso salvo em {progress_file}")
    
    def load_progress(self) -> bool:
        """Carrega progresso anterior se existir."""
        progress_file = Path(self.config.output_dir) / "progress.pkl"
        if progress_file.exists():
            with open(progress_file, 'rb') as f:
                data = pickle.load(f)
                self.graph = data['graph']
                self.edges = data['edges']
                self.visited = data['visited']
                self.queue = deque(data['queue'])
                self.user_id_cache = data.get('user_id_cache', {})
            logger.info(f"📂 Progresso carregado: {len(self.graph)} nós, {len(self.edges)} arestas")
            return True
        return False
    
    def export_to_json(self, filename: str = "graph.json"):
        """Exporta o grafo para JSON."""
        output_path = Path(self.config.output_dir) / filename
        
        data = {
            "metadata": {
                "total_nodes": len(self.graph),
                "total_edges": len(self.edges),
                "generated_at": datetime.now().isoformat(),
                "api_requests": self.api_client.request_count if self.api_client else 0,
                "config": {
                    "max_depth": self.config.max_depth,
                    "max_followers_per_user": self.config.max_followers_per_user,
                    "max_following_per_user": self.config.max_following_per_user
                }
            },
            "nodes": [
                {
                    "id": node.username,
                    "user_id": node.user_id,
                    "full_name": node.full_name,
                    "is_private": node.is_private,
                    "is_verified": node.is_verified,
                    "depth": node.depth,
                    "followers_count": len(node.followers),
                    "following_count": len(node.following),
                    "collected": node.collected
                }
                for node in self.graph.values()
            ],
            "edges": [
                {"source": e[0], "target": e[1], "type": e[2]}
                for e in self.edges
            ]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"📁 Grafo exportado para: {output_path}")
        return output_path
    
    def export_to_gexf(self, filename: str = "graph.gexf"):
        """Exporta o grafo para formato GEXF (Gephi)."""
        try:
            import networkx as nx
            
            G = nx.DiGraph()
            
            # Adiciona nós
            for username, node in self.graph.items():
                G.add_node(
                    username,
                    label=username,
                    depth=node.depth,
                    full_name=node.full_name or "",
                    is_verified=node.is_verified,
                    is_private=node.is_private,
                    followers_count=len(node.followers),
                    following_count=len(node.following)
                )
            
            # Adiciona arestas
            for source, target, edge_type in self.edges:
                G.add_edge(source, target, type=edge_type)
            
            output_path = Path(self.config.output_dir) / filename
            nx.write_gexf(G, output_path)
            
            logger.info(f"📁 Grafo GEXF exportado para: {output_path}")
            return output_path
            
        except ImportError:
            logger.warning("⚠️ NetworkX não instalado. Instale com: pip install networkx")
            return None
    
    def export_to_graphml(self, filename: str = "graph.graphml"):
        """Exporta o grafo para formato GraphML."""
        try:
            import networkx as nx
            
            G = nx.DiGraph()
            
            for username, node in self.graph.items():
                G.add_node(
                    username,
                    depth=node.depth,
                    collected=node.collected,
                    is_verified=node.is_verified
                )
            
            for source, target, edge_type in self.edges:
                G.add_edge(source, target, relationship=edge_type)
            
            output_path = Path(self.config.output_dir) / filename
            nx.write_graphml(G, output_path)
            
            logger.info(f"📁 Grafo GraphML exportado para: {output_path}")
            return output_path
            
        except ImportError:
            logger.warning("⚠️ NetworkX não instalado. Instale com: pip install networkx")
            return None


def main():
    """Função principal."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║     📊 Instagram Graph Generator usando HikerAPI 📊          ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  ✅ Usando HikerAPI - Não precisa de conta do Instagram!     ║
    ║  ⚠️  Use apenas para fins educacionais e de pesquisa         ║
    ║  📊 Perfis privados não podem ser acessados                  ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Token do HikerAPI (pode ser configurado aqui ou solicitado ao usuário)
    HIKERAPI_TOKEN = "46fz3hmrbdfh0ti4ipx785lrucv228iz"
    
    # Configuração
    config = GraphConfig(
        hikerapi_token=HIKERAPI_TOKEN,
        max_depth=1,                    # Profundidade do grafo (1 = apenas conexões diretas)
        max_followers_per_user=10000,   # Limite de seguidores por usuário (bem alto para pegar todos)
        max_following_per_user=10000,   # Limite de seguidos por usuário (bem alto para pegar todos)
        max_total_users=50000,          # Máximo total de usuários (bem alto para pegar todos)
        min_delay_between_requests=1.0, # Delay mínimo (segundos)
        max_delay_between_requests=10.0, # Delay máximo (segundos)
        output_dir="./output"
    )
    
    generator = InstagramGraphGenerator(config)
    
    # Solicita username do perfil inicial
    print("\n📝 Configuração:")
    seed_username = input("Username do perfil inicial (sem @): ").strip()
    
    if not seed_username:
        print("❌ Username é obrigatório!")
        return
    
    # Pergunta se quer continuar de onde parou
    if generator.load_progress():
        resume = input("Progresso anterior encontrado. Continuar? (s/n): ").strip().lower()
        if resume != 's':
            generator.graph = {}
            generator.edges = []
            generator.visited = set()
            generator.queue = deque()
            generator.user_id_cache = {}
    
    try:
        # Inicializa API
        generator.initialize_api()
        
        # Gera o grafo
        generator.generate_graph(seed_username)
        
        # Exporta resultados
        generator.export_to_json()
        generator.export_to_gexf()
        generator.export_to_graphml()
        
        print("\n✅ Processo concluído com sucesso!")
        print(f"📁 Resultados salvos em: {config.output_dir}")
        print(f"\n📊 Para visualizar o grafo, execute:")
        print(f"   python graph_visualizer.py")
        
    except KeyboardInterrupt:
        print("\n\n⏸️ Interrompido pelo usuário. Salvando progresso...")
        generator.save_progress()
        generator.export_to_json("graph_partial.json")
        print("💾 Progresso salvo. Você pode continuar depois.")
    except Exception as e:
        logger.error(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        generator.save_progress()


if __name__ == "__main__":
    main()
