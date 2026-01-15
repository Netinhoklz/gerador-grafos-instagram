# 📊 Gerador de Grafos do Instagram usando Osintgram

Este projeto permite gerar grafos visuais da rede social do Instagram a partir de um perfil central, mapeando seguidores e seguidos de forma recursiva.

## ⚠️ Aviso Importante

- **Use apenas para fins educacionais e de pesquisa**
- **NÃO use sua conta principal do Instagram!** Crie uma conta secundária
- Perfis privados não podem ser acessados
- O uso excessivo pode resultar em bloqueio temporário da conta

## 📋 Requisitos

- Python 3.8+
- [Osintgram](https://github.com/Datalux/Osintgram) instalado e configurado

## 🚀 Instalação

### 1. Clone o Osintgram

```bash
git clone https://github.com/Datalux/Osintgram.git
cd Osintgram
pip install -r requirements.txt
```

### 2. Configure as credenciais do Osintgram

Edite o arquivo `Osintgram/config/credentials.ini`:

```ini
[Credentials]
username = sua_conta_secundaria
password = sua_senha
```

### 3. Instale as dependências deste projeto

```bash
cd grafo_instagram
pip install -r requirements.txt
```

## 💻 Como Usar

### Passo 1: Gerar o Grafo

```bash
python instagram_graph_generator.py
```

Você será solicitado a fornecer:
- Caminho para a pasta do Osintgram (ex: `C:\Users\seu_usuario\Osintgram`)
- Username do perfil inicial (sem o @)

### Passo 2: Visualizar o Grafo

Após gerar os dados:

```bash
python graph_visualizer.py
```

Isso criará:
- `graph_matplotlib.png` - Imagem estática do grafo
- `graph_interactive.html` - Visualização interativa (abra no navegador)

## ⚙️ Configurações

Você pode ajustar as configurações no arquivo `instagram_graph_generator.py`:

```python
config = GraphConfig(
    max_depth=2,                    # Profundidade máxima (1-3 recomendado)
    max_followers_per_user=30,      # Limite de seguidores por usuário
    max_following_per_user=30,      # Limite de seguidos por usuário
    max_total_users=100,            # Máximo total de usuários
    min_delay_between_requests=5.0, # Delay mínimo (segundos)
    max_delay_between_requests=12.0,# Delay máximo (segundos)
)
```

## 🛡️ Técnicas Anti-Bloqueio Implementadas

Este script implementa diversas técnicas para evitar bloqueio da conta:

1. **Delays Aleatórios**: Tempo variável entre requisições (5-12 segundos)
2. **Pausas Longas**: A cada 10 requisições, pausa de 45-90 segundos
3. **Sessões Limitadas**: Máximo de 30 requisições por sessão, depois pausa de 5-10 minutos
4. **Pausas de "Café"**: 5% de chance de fazer uma pausa maior (1-3 minutos)
5. **Variação Noturna**: Requisições mais lentas durante a noite
6. **Salvamento de Progresso**: Se interrompido, pode continuar de onde parou

## 📁 Arquivos de Saída

Todos os arquivos são salvos na pasta `output/`:

| Arquivo | Descrição |
|---------|-----------|
| `graph.json` | Dados do grafo em formato JSON |
| `graph.gexf` | Formato GEXF para Gephi |
| `graph.graphml` | Formato GraphML |
| `graph_matplotlib.png` | Visualização estática |
| `graph_interactive.html` | Visualização interativa |
| `progress.pkl` | Arquivo de progresso |

## 📊 Interpretando as Visualizações

### Cores dos Nós
- 🔴 **Vermelho**: Perfil central (profundidade 0)
- 🔵 **Azul escuro**: Conexões diretas (profundidade 1)
- ⚫ **Azul muito escuro**: Conexões secundárias (profundidade 2)

### Tamanho dos Nós
- Nós maiores = mais conexões (seguidores + seguidos)

### Arestas
- Direção indica quem segue quem
- Se A → B, então A segue B

## 🔧 Solução de Problemas

### Erro "challenge_required"
O Instagram detectou atividade suspeita. Solução:
1. Faça login manualmente na sua conta secundária
2. Complete o desafio de segurança
3. Aguarde algumas horas antes de continuar

### Erro "Osintgram não encontrado"
Certifique-se de que:
1. O Osintgram está instalado corretamente
2. Você forneceu o caminho correto para a pasta

### Perfil privado
O Osintgram não pode acessar perfis privados a menos que você os siga.

## 📝 Exemplo de Uso

```python
from instagram_graph_generator import InstagramGraphGenerator, GraphConfig

# Configuração personalizada
config = GraphConfig(
    max_depth=1,
    max_followers_per_user=20,
    max_total_users=50
)

# Cria o gerador
generator = InstagramGraphGenerator(config)

# Inicializa com o caminho do Osintgram
generator.initialize_osintgram("C:/caminho/para/Osintgram")

# Gera o grafo
generator.generate_graph("username_alvo")

# Exporta
generator.export_to_json()
generator.export_to_gexf()
```

## 📌 Notas Importantes

1. **Velocidade**: O processo é intencionalmente lento para evitar bloqueios
2. **Tempo estimado**: Para 100 usuários, pode levar várias horas
3. **Interrupção**: Pressione Ctrl+C para parar - o progresso será salvo
4. **Continuação**: O script perguntará se deseja continuar de onde parou

## 📜 Licença

Este projeto é apenas para fins educacionais. Use com responsabilidade.

## 🤝 Contribuição

Contribuições são bem-vindas! Abra uma issue ou pull request.
"# gerador-grafos-instagram" 
"# gerador-grafos-instagram" 
