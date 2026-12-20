#include <algorithm>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <queue>
#include <string>
#include <vector>

struct Arista {
    int destino;
    double peso;
};

struct Estado {
    double dist;
    int nodo;
    bool operator>(const Estado& otro) const {
        return dist > otro.dist;
    }
};

// Divide una línea CSV respetando campos entre comillas dobles
std::vector<std::string> parsear_linea_csv(const std::string& linea) {
    std::vector<std::string> campos;
    std::string actual;
    bool entre_comillas = false;

    for (size_t i = 0; i < linea.size(); ++i) {
        char c = linea[i];
        if (c == '"') {
            if (entre_comillas && i + 1 < linea.size() && linea[i + 1] == '"') {
                actual.push_back('"');
                ++i;
            } else {
                entre_comillas = !entre_comillas;
            }
        } else if (c == ',' && !entre_comillas) {
            campos.push_back(actual);
            actual.clear();
        } else {
            actual.push_back(c);
        }
    }
    campos.push_back(actual);
    return campos;
}

std::vector<std::string> cargar_nombres_nodos(const std::string& ruta_csv, int num_nodos) {
    std::vector<std::string> nombres(num_nodos, "Desconocida");
    std::ifstream file(ruta_csv);
    if (!file) return nombres;

    std::string linea;
    if (!std::getline(file, linea)) return nombres; // cabecera
    std::vector<std::string> cabecera = parsear_linea_csv(linea);

    int col_nombre = 1; // por defecto stop_name si no se encuentra node_id
    int col_node_id = -1;
    for (size_t i = 0; i < cabecera.size(); ++i) {
        if (cabecera[i] == "stop_name") col_nombre = static_cast<int>(i);
        if (cabecera[i] == "node_id") col_node_id = static_cast<int>(i);
    }

    int fila_idx = 0;
    while (std::getline(file, linea)) {
        if (linea.empty()) continue;
        std::vector<std::string> cols = parsear_linea_csv(linea);
        int idx = fila_idx;
        if (col_node_id >= 0 && col_node_id < static_cast<int>(cols.size())) {
            try {
                idx = std::stoi(cols[col_node_id]);
            } catch (...) {
                idx = fila_idx;
            }
        }
        if (idx >= 0 && idx < num_nodos && col_nombre < static_cast<int>(cols.size())) {
            nombres[idx] = cols[col_nombre];
        }
        ++fila_idx;
    }
    return nombres;
}

int main(int argc, char* argv[]) {
    if (argc < 4) {
        std::cerr << "Uso: " << argv[0] << " <grafo.txt> <origen_id> <destino_id> [nodos.csv]\n";
        return 1;
    }

    std::string ruta_grafo = argv[1];
    int origen = 0;
    int destino = 0;
    try {
        origen = std::stoi(argv[2]);
        destino = std::stoi(argv[3]);
    } catch (...) {
        std::cerr << "Error: origen_id y destino_id deben ser enteros.\n";
        return 1;
    }
    std::string ruta_nodos = (argc >= 5) ? argv[4] : "nodos.csv";

    std::ifstream in(ruta_grafo);
    if (!in) {
        std::cerr << "Error al abrir " << ruta_grafo << "\n";
        return 1;
    }

    int N = 0, M = 0;
    if (!(in >> N >> M) || N <= 0 || M < 0) {
        std::cerr << "Cabecera de grafo invalida en " << ruta_grafo << "\n";
        return 1;
    }

    if (origen < 0 || origen >= N || destino < 0 || destino >= N) {
        std::cerr << "IDs de nodo fuera de rango [0, " << N - 1 << "]\n";
        return 1;
    }

    std::vector<std::vector<Arista>> adj(N);
    for (int i = 0; i < M; ++i) {
        int u, v;
        double w;
        if (!(in >> u >> v >> w)) break;
        if (u >= 0 && u < N && v >= 0 && v < N && w >= 0.0) {
            adj[u].push_back({v, w});
        }
    }

    const double INF = std::numeric_limits<double>::infinity();
    std::vector<double> dist(N, INF);
    std::vector<int> padre(N, -1);

    auto t_inicio = std::chrono::steady_clock::now();

    dist[origen] = 0.0;
    std::priority_queue<Estado, std::vector<Estado>, std::greater<Estado>> pq;
    pq.push({0.0, origen});

    long long nodos_explorados = 0;
    while (!pq.empty()) {
        Estado actual = pq.top();
        pq.pop();

        int u = actual.nodo;
        double d = actual.dist;

        if (d > dist[u]) continue;
        ++nodos_explorados;
        if (u == destino) break;

        for (const auto& arista : adj[u]) {
            int v = arista.destino;
            double nd = d + arista.peso;
            if (nd < dist[v]) {
                dist[v] = nd;
                padre[v] = u;
                pq.push({nd, v});
            }
        }
    }

    auto t_fin = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t_fin - t_inicio).count();

    std::vector<std::string> nombres = cargar_nombres_nodos(ruta_nodos, N);

    std::cout << std::fixed << std::setprecision(2);
    if (dist[destino] == INF) {
        std::cout << "No existe camino desde " << origen << " (" << nombres[origen]
                  << ") hasta " << destino << " (" << nombres[destino] << ").\n";
        std::cout << "Nodos extraidos de PQ: " << nodos_explorados << "\n";
        std::cout << "Tiempo ejecucion Dijkstra: " << ms << " ms\n";
    } else {
        std::vector<int> camino;
        for (int curr = destino; curr != -1; curr = padre[curr]) {
            camino.push_back(curr);
        }
        std::reverse(camino.begin(), camino.end());

        std::cout << "Origen: " << origen << " (" << nombres[origen] << ")\n";
        std::cout << "Destino: " << destino << " (" << nombres[destino] << ")\n";
        std::cout << "Tiempo minimo acumulado: " << dist[destino] << " min\n";
        std::cout << "Paradas en el camino: " << camino.size() << "\n";
        std::cout << "Nodos extraidos de PQ: " << nodos_explorados << "\n";
        std::cout << "Tiempo ejecucion Dijkstra: " << ms << " ms\n";
        std::cout << "Ruta: ";
        for (size_t i = 0; i < camino.size(); ++i) {
            std::cout << nombres[camino[i]] << " [" << camino[i] << "]";
            if (i + 1 < camino.size()) std::cout << " -> ";
        }
        std::cout << "\n";
    }

    return 0;
}
