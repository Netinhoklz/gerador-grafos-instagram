"""
Instagram Graph Generator using Osintgram
==========================================

Este script gera um grafo da rede social do Instagram a partir de um perfil central,
coletando seguidores e seguidos de forma recursiva.

AVISO: Use este script apenas para fins educacionais e de pesquisa.
NÃO use sua conta principal do Instagram! Crie uma conta secundária.

Autor: Gerador de Grafos Instagram
"""

import os
import sys
import json
import time
import random
import logging
import subprocess
from datetime import datetime, timedelta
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
    followers_count: int = 0
    following_count: int = 0
    collected: bool = False
    depth: int = 0
    followers: List[str] = field(default_factory=list)
    following: List[str] = field(default_factory=list)


@dataclass
class GraphConfig:
    """Configurações do gerador de grafos."""
    # Configurações de profundidade
    max_depth: int = 2  # Profundidade máxima de busca (recomendado: 1-2)
    max_followers_per_user: int = 50  # Limite de seguidores por usuário
    max_following_per_user: int = 50  # Limite de seguidos por usuário
    max_total_users: int = 200  # Máximo de usuários no grafo
    
    # Configurações anti-bloqueio (MUITO IMPORTANTE!)
    min_delay_between_requests: float = 3.0  # Delay mínimo entre requisições (segundos)
    max_delay_between_requests: float = 8.0  # Delay máximo entre requisições
    long_pause_after_requests: int = 15  # Pausa longa a cada N requisições
    long_pause_duration: Tuple[int, int] = (30, 60)  # Duração da pausa longa (min, max)
    
    # Horários de "descanso" para simular comportamento humano
    rest_probability: float = 0.05  # 5% de chance de fazer uma pausa maior
    rest_duration: Tuple[int, int] = (60, 180)  # Pausa de descanso (1-3 min)
    
    # Variação natural no comportamento
    session_max_requests: int = 50  # Máximo de requisições por sessão
    session_break: Tuple[int, int] = (300, 600)  # Pausa entre sessões (5-10 min)
    
    # Configurações de saída
    output_dir: str = "./output"
    save_intermediate: bool = True  # Salvar progresso intermediário
    
    # Caminho do Osintgram
    osintgram_path: str = ""  # Será configurado pelo usuário


class HumanBehaviorSimulator:
    """Simula comportamento humano para evitar detecção."""
    
    def __init__(self, config: GraphConfig):
        self.config = config
        self.request_count = 0
        self.session_request_count = 0
        self.last_request_time = None
        self.session_start_time = datetime.now()
        
    def random_delay(self) -> float:
        """Gera um delay aleatório entre requisições."""
        base_delay = random.uniform(
            self.config.min_delay_between_requests,
            self.config.max_delay_between_requests
        )
        
        # Adiciona variação baseada na hora do dia (mais lento à noite)
        hour = datetime.now().hour
        if 23 <= hour or hour < 7:
            base_delay *= random.uniform(1.5, 2.5)
        
        # Ocasionalmente, faz micro-pausas
        if random.random() < 0.1:
            base_delay += random.uniform(1, 3)
            
        return base_delay
    
    def should_take_rest(self) -> bool:
        """Verifica se deve fazer uma pausa de descanso."""
        return random.random() < self.config.rest_probability
    
    def should_take_long_pause(self) -> bool:
        """Verifica se deve fazer uma pausa longa."""
        return self.request_count > 0 and \
               self.request_count % self.config.long_pause_after_requests == 0
    
    def should_end_session(self) -> bool:
        """Verifica se deve terminar a sessão atual."""
        return self.session_request_count >= self.config.session_max_requests
    
    def wait_human_like(self):
        """Aguarda com comportamento semelhante a um humano."""
        self.request_count += 1
        self.session_request_count += 1
        
        # Pausa de fim de sessão
        if self.should_end_session():
            pause = random.randint(*self.config.session_break)
            logger.info(f"📱 Fim de sessão. Descansando por {pause // 60} minutos...")
            time.sleep(pause)
            self.session_request_count = 0
            self.session_start_time = datetime.now()
            return
        
        # Pausa longa periódica
        if self.should_take_long_pause():
            pause = random.randint(*self.config.long_pause_duration)
            logger.info(f"⏸️ Pausa longa de {pause} segundos...")
            time.sleep(pause)
            return
        
        # Pausa de descanso aleatória
        if self.should_take_rest():
            rest = random.randint(*self.config.rest_duration)
            logger.info(f"☕ Pausa para café de {rest} segundos...")
            time.sleep(rest)
            return
        
        # Delay normal
        delay = self.random_delay()
        logger.debug(f"⏳ Aguardando {delay:.2f} segundos...")
        time.sleep(delay)


class OsintgramWrapper:
    """Wrapper para interagir com o Osintgram."""
    
    def __init__(self, osintgram_path: str, config: GraphConfig):
        self.osintgram_path = Path(osintgram_path)
        self.config = config
        self.behavior = HumanBehaviorSimulator(config)
        
        if not self.osintgram_path.exists():
            raise FileNotFoundError(
                f"Osintgram não encontrado em: {osintgram_path}\n"
                "Por favor, clone o Osintgram: git clone https://github.com/Datalux/Osintgram.git"
            )
    
    def _run_osintgram_command(self, target: str, command: str) -> Optional[str]:
        """Executa um comando do Osintgram."""
        try:
            # Simula comportamento humano antes da requisição
            self.behavior.wait_human_like()
            
            # Monta o comando
            cmd = [
                sys.executable,  # Python atual
                str(self.osintgram_path / "main.py"),
                target,
                "--command", command
            ]
            
            logger.info(f"🔍 Executando: {command} para @{target}")
            
            # Executa o comando
            result = subprocess.run(
                cmd,
                cwd=str(self.osintgram_path),
                capture_output=True,
                text=True,
                timeout=120  # Timeout de 2 minutos
            )
            
            if result.returncode == 0:
                return result.stdout
            else:
                logger.warning(f"⚠️ Erro ao executar comando: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error(f"❌ Timeout ao executar comando para @{target}")
            return None
        except Exception as e:
            logger.error(f"❌ Erro: {e}")
            return None
    
    def get_followers(self, target: str, limit: int = None) -> List[str]:
        """Obtém a lista de seguidores de um usuário."""
        output = self._run_osintgram_command(target, "followers")
        if not output:
            return []
        
        followers = self._parse_user_list(output)
        if limit:
            followers = followers[:limit]
            
        logger.info(f"✅ Encontrados {len(followers)} seguidores de @{target}")
        return followers
    
    def get_following(self, target: str, limit: int = None) -> List[str]:
        """Obtém a lista de usuários seguidos."""
        output = self._run_osintgram_command(target, "followings")
        if not output:
            return []
        
        following = self._parse_user_list(output)
        if limit:
            following = following[:limit]
            
        logger.info(f"✅ Encontrados {len(following)} seguindo de @{target}")
        return following
    
    def get_user_info(self, target: str) -> Optional[Dict]:
        """Obtém informações do perfil do usuário."""
        output = self._run_osintgram_command(target, "info")
        if not output:
            return None
        
        return self._parse_user_info(output)
    
    def _parse_user_list(self, output: str) -> List[str]:
        """Faz parse da lista de usuários retornada pelo Osintgram."""
        users = []
        lines = output.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            # Osintgram retorna no formato: "username" ou "id: username"
            if line and not line.startswith('[') and not line.startswith('='):
                # Remove possíveis prefixos e sufixos
                username = line.split(':')[-1].strip()
                username = username.strip('"\'')
                if username and not username.startswith('Run'):
                    users.append(username)
        
        return users
    
    def _parse_user_info(self, output: str) -> Dict:
        """Faz parse das informações do usuário."""
        info = {}
        lines = output.strip().split('\n')
        
        for line in lines:
            if ':' in line:
                key, value = line.split(':', 1)
                info[key.strip().lower()] = value.strip()
        
        return info


class InstagramGraphGenerator:
    """Gerador principal do grafo do Instagram."""
    
    def __init__(self, config: GraphConfig):
        self.config = config
        self.graph: Dict[str, UserNode] = {}
        self.edges: List[Tuple[str, str, str]] = []  # (from, to, type)
        self.visited: Set[str] = set()
        self.queue: deque = deque()
        self.osintgram: Optional[OsintgramWrapper] = None
        
        # Cria diretório de saída
        Path(config.output_dir).mkdir(parents=True, exist_ok=True)
    
    def initialize_osintgram(self, osintgram_path: str):
        """Inicializa o wrapper do Osintgram."""
        self.config.osintgram_path = osintgram_path
        self.osintgram = OsintgramWrapper(osintgram_path, self.config)
        logger.info("✅ Osintgram inicializado com sucesso!")
    
    def add_user(self, username: str, depth: int = 0) -> UserNode:
        """Adiciona um usuário ao grafo."""
        if username not in self.graph:
            self.graph[username] = UserNode(username=username, depth=depth)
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
        if not self.osintgram:
            raise RuntimeError("Osintgram não inicializado!")
        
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
        
        logger.info(f"\n{'='*50}")
        logger.info(f"📊 Coletando dados de @{username} (profundidade: {depth})")
        logger.info(f"{'='*50}")
        
        try:
            # Coleta seguidores
            logger.info(f"👥 Buscando seguidores de @{username}...")
            followers = self.osintgram.get_followers(
                username, 
                self.config.max_followers_per_user
            )
            user.followers = followers
            
            for follower in followers:
                # Adiciona seguidor ao grafo
                follower_node = self.add_user(follower, depth + 1)
                # Aresta: follower -> username (segue)
                self.add_edge(follower, username, "follows")
                
                # Adiciona à fila se não foi visitado
                if follower not in self.visited and depth + 1 <= self.config.max_depth:
                    self.queue.append((follower, depth + 1))
            
            # Coleta seguidos
            logger.info(f"👤 Buscando quem @{username} segue...")
            following = self.osintgram.get_following(
                username, 
                self.config.max_following_per_user
            )
            user.following = following
            
            for followed in following:
                # Adiciona seguido ao grafo
                followed_node = self.add_user(followed, depth + 1)
                # Aresta: username -> followed (segue)
                self.add_edge(username, followed, "follows")
                
                # Adiciona à fila se não foi visitado
                if followed not in self.visited and depth + 1 <= self.config.max_depth:
                    self.queue.append((followed, depth + 1))
            
            user.collected = True
            self.visited.add(username)
            
            # Salva progresso intermediário
            if self.config.save_intermediate:
                self.save_progress()
            
            logger.info(f"✅ @{username}: {len(followers)} seguidores, {len(following)} seguindo")
            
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
                'queue': list(self.queue)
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
                "config": {
                    "max_depth": self.config.max_depth,
                    "max_followers_per_user": self.config.max_followers_per_user,
                    "max_following_per_user": self.config.max_following_per_user
                }
            },
            "nodes": [
                {
                    "id": node.username,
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
                    depth=node.depth,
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
                    collected=node.collected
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
    ║     📊 Instagram Graph Generator usando Osintgram 📊         ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  ⚠️  AVISO IMPORTANTE:                                       ║
    ║  • Use apenas para fins educacionais e de pesquisa           ║
    ║  • NÃO use sua conta principal do Instagram                  ║
    ║  • Crie uma conta secundária para usar esta ferramenta       ║
    ║  • Perfis privados não podem ser acessados                   ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Configuração
    config = GraphConfig(
        max_depth=2,                    # Profundidade do grafo
        max_followers_per_user=30,      # Limite de seguidores por usuário
        max_following_per_user=30,      # Limite de seguidos por usuário
        max_total_users=100,            # Máximo total de usuários
        min_delay_between_requests=5.0, # Delay mínimo (segundos)
        max_delay_between_requests=12.0,# Delay máximo (segundos)
        long_pause_after_requests=10,   # Pausa longa a cada N requisições
        long_pause_duration=(45, 90),   # Duração da pausa longa
        session_max_requests=30,        # Máximo por sessão
        session_break=(300, 600),       # Pausa entre sessões (5-10 min)
        output_dir="./output"
    )
    
    generator = InstagramGraphGenerator(config)
    
    # Solicita configurações do usuário
    print("\n📝 Configuração:")
    
    osintgram_path = input("Caminho para o diretório do Osintgram: ").strip()
    if not osintgram_path:
        osintgram_path = "./Osintgram"
    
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
    
    try:
        # Inicializa Osintgram
        generator.initialize_osintgram(osintgram_path)
        
        # Gera o grafo
        generator.generate_graph(seed_username)
        
        # Exporta resultados
        generator.export_to_json()
        generator.export_to_gexf()
        generator.export_to_graphml()
        
        print("\n✅ Processo concluído com sucesso!")
        print(f"📁 Resultados salvos em: {config.output_dir}")
        
    except FileNotFoundError as e:
        print(f"\n❌ Erro: {e}")
        print("\nPara instalar o Osintgram:")
        print("1. git clone https://github.com/Datalux/Osintgram.git")
        print("2. cd Osintgram")
        print("3. pip install -r requirements.txt")
        print("4. Configure credentials.ini com suas credenciais")
    except KeyboardInterrupt:
        print("\n\n⏸️ Interrompido pelo usuário. Salvando progresso...")
        generator.save_progress()
        generator.export_to_json("graph_partial.json")
        print("💾 Progresso salvo. Você pode continuar depois.")
    except Exception as e:
        logger.error(f"❌ Erro inesperado: {e}")
        generator.save_progress()


if __name__ == "__main__":
    main()
