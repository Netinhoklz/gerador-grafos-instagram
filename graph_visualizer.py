"""
Visualizador de Grafos do Instagram
====================================

Este módulo cria visualizações interativas do grafo gerado.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)

# Verifica dependências opcionais
try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False

try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

try:
    from pyvis.network import Network
    HAS_PYVIS = True
except ImportError:
    HAS_PYVIS = False


class GraphVisualizer:
    """Visualizador de grafos do Instagram."""
    
    def __init__(self, output_dir: str = "./output"):
        self.output_dir = Path(output_dir)
        self.graph_data = None
        
        if not HAS_NETWORKX:
            logger.warning("⚠️ NetworkX não instalado. Instale com: pip install networkx")
    
    def load_graph(self, json_file: str = "graph.json"):
        """Carrega o grafo de um arquivo JSON."""
        file_path = self.output_dir / json_file
        
        if not file_path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            self.graph_data = json.load(f)
        
        logger.info(f"✅ Grafo carregado: {len(self.graph_data['nodes'])} nós, {len(self.graph_data['edges'])} arestas")
        return self.graph_data
    
    def create_networkx_graph(self) -> 'nx.DiGraph':
        """Cria um grafo NetworkX a partir dos dados."""
        if not HAS_NETWORKX:
            raise ImportError("NetworkX não instalado")
        
        if not self.graph_data:
            raise ValueError("Nenhum grafo carregado. Use load_graph() primeiro.")
        
        G = nx.DiGraph()
        
        # Adiciona nós
        for node in self.graph_data['nodes']:
            G.add_node(
                node['id'],
                depth=node['depth'],
                followers_count=node.get('followers_count', 0),
                following_count=node.get('following_count', 0),
                collected=node.get('collected', False)
            )
        
        # Adiciona arestas
        for edge in self.graph_data['edges']:
            G.add_edge(
                edge['source'],
                edge['target'],
                type=edge.get('type', 'follows')
            )
        
        return G
    
    def visualize_matplotlib(self, filename: str = "graph_matplotlib.png", figsize: Tuple[int, int] = (20, 20)):
        """Cria visualização estática usando Matplotlib."""
        if not HAS_MATPLOTLIB or not HAS_NETWORKX:
            raise ImportError("Matplotlib e/ou NetworkX não instalados")
        
        G = self.create_networkx_graph()
        
        # Configuração do layout
        plt.figure(figsize=figsize, facecolor='#1a1a2e')
        
        # Layout do grafo
        if len(G.nodes()) < 50:
            pos = nx.spring_layout(G, k=3, iterations=50, seed=42)
        else:
            pos = nx.kamada_kawai_layout(G)
        
        # Cores baseadas na profundidade
        depth_colors = {0: '#e94560', 1: '#0f3460', 2: '#16213e'}
        node_colors = [
            depth_colors.get(G.nodes[node].get('depth', 0), '#16213e')
            for node in G.nodes()
        ]
        
        # Tamanho baseado em conexões
        node_sizes = [
            max(300, (G.degree(node) * 100))
            for node in G.nodes()
        ]
        
        # Desenha as arestas
        nx.draw_networkx_edges(
            G, pos,
            edge_color='#4a4a6a',
            alpha=0.4,
            arrows=True,
            arrowsize=10,
            connectionstyle="arc3,rad=0.1"
        )
        
        # Desenha os nós
        nx.draw_networkx_nodes(
            G, pos,
            node_color=node_colors,
            node_size=node_sizes,
            alpha=0.9,
            edgecolors='white',
            linewidths=1
        )
        
        # Desenha labels apenas para nós principais
        central_nodes = sorted(G.nodes(), key=lambda x: G.degree(x), reverse=True)[:20]
        labels = {node: node for node in central_nodes}
        nx.draw_networkx_labels(
            G, pos,
            labels=labels,
            font_size=8,
            font_color='white',
            font_weight='bold'
        )
        
        # Título e legenda
        plt.title('Grafo da Rede Social do Instagram', fontsize=20, color='white', pad=20)
        
        # Legenda
        legend_elements = [
            plt.scatter([], [], c='#e94560', s=200, label='Perfil Central (depth=0)'),
            plt.scatter([], [], c='#0f3460', s=150, label='Conexões diretas (depth=1)'),
            plt.scatter([], [], c='#16213e', s=100, label='Conexões secundárias (depth=2)')
        ]
        plt.legend(
            handles=legend_elements,
            loc='upper left',
            fontsize=10,
            facecolor='#1a1a2e',
            labelcolor='white'
        )
        
        plt.axis('off')
        plt.tight_layout()
        
        # Salva o arquivo
        output_path = self.output_dir / filename
        plt.savefig(output_path, dpi=150, facecolor='#1a1a2e', edgecolor='none', bbox_inches='tight')
        plt.close()
        
        logger.info(f"📊 Visualização salva em: {output_path}")
        return output_path
    
    def visualize_interactive(self, filename: str = "graph_interactive.html"):
        """Cria visualização interativa usando PyVis."""
        if not HAS_PYVIS:
            raise ImportError("PyVis não instalado. Instale com: pip install pyvis")
        
        if not self.graph_data:
            raise ValueError("Nenhum grafo carregado. Use load_graph() primeiro.")
        
        # Cria rede PyVis
        net = Network(
            height="900px",
            width="100%",
            bgcolor="#1a1a2e",
            font_color="white",
            directed=True
        )
        
        # Configurações de física
        net.barnes_hut(
            gravity=-8000,
            central_gravity=0.3,
            spring_length=200,
            spring_strength=0.01,
            damping=0.09
        )
        
        # Cores por profundidade
        depth_colors = {
            0: '#e94560',  # Vermelho - central
            1: '#0f3460',  # Azul escuro - diretos
            2: '#16213e'   # Azul mais escuro - secundários
        }
        
        # Adiciona nós
        for node in self.graph_data['nodes']:
            depth = node.get('depth', 0)
            color = depth_colors.get(depth, '#16213e')
            
            # Tamanho baseado em conexões
            size = 20 + (node.get('followers_count', 0) + node.get('following_count', 0)) * 2
            size = min(size, 100)  # Limita tamanho máximo
            
            title = f"""
            <b>@{node['id']}</b><br>
            Profundidade: {depth}<br>
            Seguidores: {node.get('followers_count', 0)}<br>
            Seguindo: {node.get('following_count', 0)}
            """
            
            net.add_node(
                node['id'],
                label=node['id'],
                title=title,
                color=color,
                size=size,
                borderWidth=2,
                borderWidthSelected=4
            )
        
        # Adiciona arestas
        for edge in self.graph_data['edges']:
            net.add_edge(
                edge['source'],
                edge['target'],
                color='#4a4a6a',
                arrows='to',
                smooth={'type': 'curvedCW', 'roundness': 0.2}
            )
        
        # Opções adicionais
        net.set_options("""
        {
            "nodes": {
                "font": {
                    "color": "white",
                    "size": 12
                },
                "shapeProperties": {
                    "borderRadius": 10
                }
            },
            "edges": {
                "smooth": {
                    "enabled": true,
                    "type": "curvedCW"
                },
                "arrows": {
                    "to": {
                        "enabled": true,
                        "scaleFactor": 0.5
                    }
                }
            },
            "physics": {
                "enabled": true,
                "stabilization": {
                    "enabled": true,
                    "iterations": 100
                }
            },
            "interaction": {
                "hover": true,
                "tooltipDelay": 100,
                "zoomView": true,
                "dragView": true
            }
        }
        """)
        
        # Salva o arquivo
        output_path = self.output_dir / filename
        net.save_graph(str(output_path))
        
        logger.info(f"🌐 Visualização interativa salva em: {output_path}")
        return output_path
    
    def generate_statistics(self) -> Dict:
        """Gera estatísticas do grafo."""
        if not HAS_NETWORKX:
            raise ImportError("NetworkX não instalado")
        
        G = self.create_networkx_graph()
        
        # Calcula métricas
        stats = {
            "total_nodes": G.number_of_nodes(),
            "total_edges": G.number_of_edges(),
            "density": nx.density(G),
            "is_connected": nx.is_weakly_connected(G),
        }
        
        # Centralidade
        if G.number_of_nodes() > 0:
            # Grau
            in_degree = dict(G.in_degree())
            out_degree = dict(G.out_degree())
            
            # Nós mais conectados
            stats["most_followers"] = sorted(
                in_degree.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            stats["most_following"] = sorted(
                out_degree.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            # Betweenness centrality (se o grafo não for muito grande)
            if G.number_of_nodes() < 500:
                betweenness = nx.betweenness_centrality(G)
                stats["key_influencers"] = sorted(
                    betweenness.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:10]
            
            # Média de conexões
            stats["avg_in_degree"] = sum(in_degree.values()) / len(in_degree) if in_degree else 0
            stats["avg_out_degree"] = sum(out_degree.values()) / len(out_degree) if out_degree else 0
        
        # Distribuição por profundidade
        depth_distribution = {}
        for node in self.graph_data['nodes']:
            depth = node.get('depth', 0)
            depth_distribution[depth] = depth_distribution.get(depth, 0) + 1
        stats["depth_distribution"] = depth_distribution
        
        return stats
    
    def print_statistics(self):
        """Imprime estatísticas do grafo."""
        stats = self.generate_statistics()
        
        print("\n" + "="*60)
        print("📊 ESTATÍSTICAS DO GRAFO")
        print("="*60)
        
        print(f"\n📍 Visão Geral:")
        print(f"   • Total de nós: {stats['total_nodes']}")
        print(f"   • Total de arestas: {stats['total_edges']}")
        print(f"   • Densidade: {stats['density']:.4f}")
        print(f"   • Grafo conectado: {'Sim' if stats['is_connected'] else 'Não'}")
        
        print(f"\n📈 Médias:")
        print(f"   • Média de seguidores: {stats['avg_in_degree']:.2f}")
        print(f"   • Média de seguindo: {stats['avg_out_degree']:.2f}")
        
        print(f"\n👥 Distribuição por Profundidade:")
        for depth, count in sorted(stats['depth_distribution'].items()):
            print(f"   • Profundidade {depth}: {count} usuários")
        
        print(f"\n🏆 Top 5 - Mais Seguidores:")
        for username, count in stats.get('most_followers', [])[:5]:
            print(f"   • @{username}: {count} seguidores")
        
        print(f"\n🔝 Top 5 - Seguem Mais Pessoas:")
        for username, count in stats.get('most_following', [])[:5]:
            print(f"   • @{username}: seguindo {count}")
        
        if 'key_influencers' in stats:
            print(f"\n⭐ Top 5 - Influenciadores Chave (Betweenness):")
            for username, score in stats.get('key_influencers', [])[:5]:
                print(f"   • @{username}: {score:.4f}")
        
        print("\n" + "="*60)


def main():
    """Função principal para visualização."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║         📊 Visualizador de Grafos do Instagram 📊            ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    output_dir = input("Diretório dos resultados [./output]: ").strip() or "./output"
    
    visualizer = GraphVisualizer(output_dir)
    
    try:
        # Carrega o grafo
        visualizer.load_graph()
        
        # Mostra estatísticas
        visualizer.print_statistics()
        
        # Cria visualizações
        print("\n🎨 Gerando visualizações...")
        
        if HAS_MATPLOTLIB:
            visualizer.visualize_matplotlib()
        else:
            print("⚠️ Matplotlib não instalado. Pulando visualização estática.")
        
        if HAS_PYVIS:
            visualizer.visualize_interactive()
        else:
            print("⚠️ PyVis não instalado. Pulando visualização interativa.")
        
        print("\n✅ Visualizações geradas com sucesso!")
        
    except FileNotFoundError as e:
        print(f"\n❌ Erro: {e}")
        print("Execute primeiro o instagram_graph_generator.py para gerar o grafo.")
    except Exception as e:
        print(f"\n❌ Erro: {e}")


if __name__ == "__main__":
    main()
