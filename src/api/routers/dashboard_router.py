"""Interface visual integrada para testes operacionais do motor Axioma."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["Workbench Visual"])

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Axioma — Workbench Operacional</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
  </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen">
  <!-- Topbar -->
  <header class="border-b border-slate-800 bg-slate-900/60 backdrop-blur sticky top-0 z-50 px-6 py-4 flex items-center justify-between">
    <div class="flex items-center space-x-3">
      <div class="h-3 w-3 rounded-full bg-emerald-500 animate-pulse"></div>
      <span class="font-mono text-lg font-bold tracking-tight text-white">AXIOMA <span class="text-xs px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-normal">Core Engine</span></span>
    </div>
    <div class="flex space-x-2">
      <button onclick="switchTab('prazos')" id="tab-btn-prazos" class="px-4 py-2 rounded-lg text-sm font-medium transition bg-emerald-600 text-white">Calculadora CPC/2015</button>
      <button onclick="switchTab('processos')" id="tab-btn-processos" class="px-4 py-2 rounded-lg text-sm font-medium transition bg-slate-800 text-slate-300 hover:bg-slate-700">Prazos & Processos</button>
      <button onclick="switchTab('ledger')" id="tab-btn-ledger" class="px-4 py-2 rounded-lg text-sm font-medium transition bg-slate-800 text-slate-300 hover:bg-slate-700">Razão Contábil</button>
    </div>
  </header>

  <main class="max-w-6xl mx-auto p-6 space-y-6">

    <!-- ABA 1: CALCULADORA CPC/2015 -->
    <section id="tab-prazos" class="space-y-6">
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <!-- Formulário -->
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm space-y-4">
          <h2 class="text-base font-semibold text-white border-b border-slate-800 pb-2">Parâmetros de Cômputo</h2>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Data-Base (Evento)</label>
            <input type="date" id="calc-data-base" value="2026-10-05" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Prazo Legal (Dias)</label>
            <input type="number" id="calc-dias" value="15" min="1" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Comunicação Oficial</label>
            <select id="calc-comunicacao" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
              <option value="DJE">Diário da Justiça Eletrônico (DJe)</option>
              <option value="INTIMACAO_ELETRONICA">Intimação Eletrônica (Portal)</option>
              <option value="INTIMACAO_PESSOAL">Intimação Pessoal / Mandado</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Regra de Contagem</label>
            <select id="calc-tipo-contagem" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
              <option value="DIAS_UTEIS">Dias Úteis (Art. 219 CPC)</option>
              <option value="DIAS_CORRIDOS">Dias Corridos (Decadência/Regra Geral)</option>
            </select>
          </div>
          <button onclick="calcularPrazo()" class="w-full py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-semibold transition flex items-center justify-center space-x-2">
            <span>Computar Prazo</span>
          </button>
        </div>

        <!-- Painel de Resultados Resumido -->
        <div class="md:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm space-y-4">
          <h2 class="text-base font-semibold text-white border-b border-slate-800 pb-2">Veredito Temporal</h2>
          <div id="resultado-vazio" class="py-12 text-center text-slate-500 text-sm">
            Clique em "Computar Prazo" para executar o motor determinístico.
          </div>
          <div id="resultado-conteudo" class="hidden space-y-4">
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div class="bg-slate-950 p-3 rounded-lg border border-slate-800">
                <div class="text-xs text-slate-400">Publicação</div>
                <div id="res-publicacao" class="text-sm font-mono font-semibold text-white mt-1">--</div>
              </div>
              <div class="bg-slate-950 p-3 rounded-lg border border-slate-800">
                <div class="text-xs text-slate-400">Dies a Quo (Início)</div>
                <div id="res-inicio" class="text-sm font-mono font-semibold text-amber-400 mt-1">--</div>
              </div>
              <div class="bg-slate-950 p-3 rounded-lg border border-slate-800">
                <div class="text-xs text-slate-400">1º Dia Contado</div>
                <div id="res-primeiro-util" class="text-sm font-mono font-semibold text-emerald-400 mt-1">--</div>
              </div>
              <div class="bg-emerald-950/40 border border-emerald-800 p-3 rounded-lg">
                <div class="text-xs text-emerald-300 font-medium">Dies ad Quem (Fatal)</div>
                <div id="res-vencimento" class="text-sm font-mono font-bold text-emerald-400 mt-1">--</div>
              </div>
            </div>

            <!-- Memorial Analítico -->
            <div>
              <h3 class="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Memorial Cronológico Passo a Passo</h3>
              <div id="res-memorial-lista" class="max-h-64 overflow-y-auto space-y-1.5 pr-2"></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ABA 2: PROCESSOS & CICLO DE VIDA DE PRAZOS -->
    <section id="tab-processos" class="hidden space-y-6">
      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- Cadastrar Processo -->
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <h2 class="text-base font-semibold text-white border-b border-slate-800 pb-2">1. Cadastrar Pasta Processual</h2>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Número Único CNJ</label>
            <input type="text" id="proc-cnj" value="0000000-07.2024.8.10.0001" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-emerald-500">
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Título da Causa</label>
            <input type="text" id="proc-titulo" value="Ação Ordinária de Cobrança" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
          </div>
          <button onclick="cadastrarProcesso()" class="w-full py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg text-sm font-medium transition">
            Registrar Processo
          </button>
          <div id="proc-status-msg" class="text-xs font-mono text-slate-400"></div>
        </div>

        <!-- Vincular Prazo -->
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <h2 class="text-base font-semibold text-white border-b border-slate-800 pb-2">2. Vincular Novo Prazo</h2>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Processo ID (UUID)</label>
            <input type="text" id="prazo-proc-id" placeholder="UUID gerado acima" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-emerald-500">
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Descrição do Ato</label>
            <input type="text" id="prazo-desc" value="Contestação à Ação" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-medium text-slate-400 mb-1">Data-Base</label>
              <input type="date" id="prazo-dt-base" value="2026-10-05" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
            </div>
            <div>
              <label class="block text-xs font-medium text-slate-400 mb-1">Dias</label>
              <input type="number" id="prazo-qtd-dias" value="15" min="1" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
            </div>
          </div>
          <button onclick="vincularPrazo()" class="w-full py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-medium transition">
            Vincular e Calcular Fatal
          </button>
        </div>
      </div>

      <!-- Tabela de Prazos Registrados -->
      <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div class="flex items-center justify-between border-b border-slate-800 pb-2">
          <h2 class="text-base font-semibold text-white">3. Prazos do Processo Ativo</h2>
          <button onclick="carregarPrazos()" class="text-xs text-slate-400 hover:text-white transition">Atualizar Lista</button>
        </div>
        <div id="prazos-tabela-container" class="overflow-x-auto text-sm">
          <div class="text-slate-500 text-center py-6 text-xs">Informe um Processo ID para visualizar os prazos cadastrados.</div>
        </div>
      </div>
    </section>

    <!-- ABA 3: RAZÃO CONTÁBIL -->
    <section id="tab-ledger" class="hidden space-y-6">
      <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <h2 class="text-base font-semibold text-white border-b border-slate-800 pb-2">Simulador de Transação em Partidas Dobradas</h2>
        <p class="text-xs text-slate-400">Garante a invariante fundamental: a soma dos Débitos deve ser estritamente idêntica à dos Créditos com precisão de 2 casas decimais.</p>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Descrição</label>
            <input type="text" id="tx-desc" value="Honorários Contratuais Iniciais" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-emerald-500">
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Valor do Lançamento (R$)</label>
            <input type="number" id="tx-valor" value="5000.00" step="0.01" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white font-mono focus:outline-none focus:border-emerald-500">
          </div>
        </div>
        <button onclick="lancarTransacaoExemplo()" class="py-2.5 px-4 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-semibold transition">
          Testar Lançamento Balanceado
        </button>
        <div id="tx-resultado" class="text-xs font-mono text-slate-400"></div>
      </div>
    </section>

  </main>

  <script>
    function switchTab(tab) {
      ['prazos', 'processos', 'ledger'].forEach(t => {
        document.getElementById(`tab-${t}`).classList.add('hidden');
        const btn = document.getElementById(`tab-btn-${t}`);
        btn.classList.remove('bg-emerald-600', 'text-white');
        btn.classList.add('bg-slate-800', 'text-slate-300');
      });
      document.getElementById(`tab-${tab}`).classList.remove('hidden');
      const activeBtn = document.getElementById(`tab-btn-${tab}`);
      activeBtn.classList.remove('bg-slate-800', 'text-slate-300');
      activeBtn.classList.add('bg-emerald-600', 'text-white');
    }

    async function calcularPrazo() {
      const data_base = document.getElementById('calc-data-base').value;
      const dias = parseInt(document.getElementById('calc-dias').value);
      const tipo_comunicacao = document.getElementById('calc-comunicacao').value;
      const tipo_contagem = document.getElementById('calc-tipo-contagem').value;

      try {
        const resp = await fetch('/api/v1/prazos/calcular', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ data_base, dias, tipo_comunicacao, tipo_contagem })
        });
        const data = await resp.json();

        if (!resp.ok) {
          alert('Erro ao calcular: ' + (data.message || JSON.stringify(data)));
          return;
        }

        document.getElementById('resultado-vazio').classList.add('hidden');
        document.getElementById('resultado-conteudo').classList.remove('hidden');

        document.getElementById('res-publicacao').innerText = data.data_publicacao;
        document.getElementById('res-inicio').innerText = data.data_inicio_contagem;
        document.getElementById('res-primeiro-util').innerText = data.data_primeiro_dia_util;
        document.getElementById('res-vencimento').innerText = data.data_vencimento;

        const lista = document.getElementById('res-memorial-lista');
        lista.innerHTML = '';
        data.memorial.forEach(m => {
          const item = document.createElement('div');
          item.className = 'flex items-center justify-between px-3 py-1.5 rounded text-xs ' + 
            (m.util ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-900/50' : 'bg-slate-950 text-slate-500 border border-slate-900');
          item.innerHTML = `
            <div class="flex items-center space-x-2">
              <span class="font-mono">${m.data}</span>
              ${m.motivo_inutilidade ? `<span class="text-[11px] text-amber-500/80">(${m.motivo_inutilidade})</span>` : ''}
            </div>
            <span class="font-bold">${m.util ? `Dia ${m.numero_dia_util}` : 'Suspenso'}</span>
          `;
          lista.appendChild(item);
        });
      } catch (err) {
        alert('Falha na requisição: ' + err);
      }
    }

    async function cadastrarProcesso() {
      const numero_cnj = document.getElementById('proc-cnj').value;
      const titulo = document.getElementById('proc-titulo').value;
      const cliente_id = "00000000-0000-0000-0000-000000000001";

      try {
        const resp = await fetch('/api/v1/processos', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ numero_cnj, titulo, cliente_id })
        });
        const data = await resp.json();
        const msg = document.getElementById('proc-status-msg');

        if (resp.ok) {
          msg.className = "text-xs font-mono text-emerald-400";
          msg.innerText = `Processo registrado! ID: ${data.id}`;
          document.getElementById('prazo-proc-id').value = data.id;
          carregarPrazos();
        } else {
          msg.className = "text-xs font-mono text-rose-400";
          msg.innerText = `Erro: ${data.message || data.detail || JSON.stringify(data)}`;
        }
      } catch (e) {
        alert(e);
      }
    }

    async function vincularPrazo() {
      const procId = document.getElementById('prazo-proc-id').value;
      if (!procId) return alert('Informe o UUID do Processo');

      const payload = {
        descricao: document.getElementById('prazo-desc').value,
        data_base: document.getElementById('prazo-dt-base').value,
        dias: parseInt(document.getElementById('prazo-qtd-dias').value),
        tipo_comunicacao: "DJE",
        tipo_contagem: "DIAS_UTEIS"
      };

      const resp = await fetch(`/api/v1/prazos/processos/${procId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await resp.json();
      if (resp.ok) {
        carregarPrazos();
      } else {
        alert('Erro ao vincular prazo: ' + (data.message || JSON.stringify(data)));
      }
    }

    async function carregarPrazos() {
      const procId = document.getElementById('prazo-proc-id').value;
      if (!procId) return;

      const resp = await fetch(`/api/v1/prazos/processos/${procId}`);
      const prazos = await resp.json();
      const container = document.getElementById('prazos-tabela-container');

      if (!Array.isArray(prazos) || prazos.length === 0) {
        container.innerHTML = '<div class="text-slate-500 text-center py-4 text-xs">Nenhum prazo cadastrado para este processo.</div>';
        return;
      }

      let html = `<table class="w-full text-left">
        <thead>
          <tr class="border-b border-slate-800 text-slate-400 text-xs">
            <th class="pb-2">Descrição</th>
            <th class="pb-2">Início</th>
            <th class="pb-2">Vencimento</th>
            <th class="pb-2">Status</th>
            <th class="pb-2 text-right">Ação</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/50">`;

      prazos.forEach(p => {
        let badgeColor = 'bg-slate-800 text-slate-300';
        if (p.status === 'CUMPRIDO_TEMPESTIVO') badgeColor = 'bg-emerald-950 text-emerald-300 border border-emerald-800';
        if (p.status === 'CUMPRIDO_INTEMPESTIVO') badgeColor = 'bg-rose-950 text-rose-300 border border-rose-800';

        html += `
          <tr class="text-xs">
            <td class="py-2.5 font-medium text-white">${p.descricao}</td>
            <td class="py-2.5 font-mono text-slate-400">${p.data_inicio_contagem}</td>
            <td class="py-2.5 font-mono font-semibold text-emerald-400">${p.data_vencimento}</td>
            <td class="py-2.5"><span class="px-2 py-0.5 rounded text-[11px] ${badgeColor}">${p.status}</span></td>
            <td class="py-2.5 text-right">
              ${p.status === 'PENDENTE' ? `
                <button onclick="cumprirPrazoPrompt('${p.id}', '${p.data_vencimento}')" class="px-2 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-[11px] font-medium">Baixar Cumprimento</button>
              ` : `<span class="text-slate-500 font-mono">${p.data_cumprimento || '--'}</span>`}
            </td>
          </tr>
        `;
      });
      html += `</tbody></table>`;
      container.innerHTML = html;
    }

    async function cumprirPrazoPrompt(prazoId, dataVencimento) {
      const dataCumprimento = prompt(`Data de Cumprimento/Protocolo (YYYY-MM-DD):\\nVencimento oficial: ${dataVencimento}`, dataVencimento);
      if (!dataCumprimento) return;

      const resp = await fetch(`/api/v1/prazos/${prazoId}/cumprir`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ data_cumprimento: dataCumprimento, observacao: "Baixado pelo Workbench" })
      });
      if (resp.ok) {
        carregarPrazos();
      } else {
        const err = await resp.json();
        alert('Erro: ' + (err.message || JSON.stringify(err)));
      }
    }

    async function lancarTransacaoExemplo() {
      const resEl = document.getElementById('tx-resultado');
      resEl.innerText = "Criando contas de teste e submetendo partidas dobradas...";

      try {
        // 1. Criar conta Débito (Banco Ativo)
        const c1Resp = await fetch('/api/v1/ledger/contas', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ codigo: "1.1.1.01." + Date.now().toString().slice(-4), nome: "Banco Conta Movimento", natureza: "ATIVO" })
        });
        const c1 = await c1Resp.json();

        // 2. Criar conta Crédito (Receita)
        const c2Resp = await fetch('/api/v1/ledger/contas', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ codigo: "3.1.1.01." + Date.now().toString().slice(-4), nome: "Receita de Honorários", natureza: "RECEITA" })
        });
        const c2 = await c2Resp.json();

        const valor = parseFloat(document.getElementById('tx-valor').value).toFixed(2);
        const desc = document.getElementById('tx-desc').value;

        // 3. Lançar Transação Balanceada
        const txResp = await fetch('/api/v1/ledger/transacoes', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            descricao: desc,
            entradas: [
              { conta_id: c1.id, tipo: "DEBITO", valor: valor },
              { conta_id: c2.id, tipo: "CREDITO", valor: valor }
            ]
          })
        });
        const tx = await txResp.json();

        if (txResp.ok) {
          resEl.className = "text-xs font-mono text-emerald-400 mt-2";
          resEl.innerText = `Transação confirmada! ID: ${tx.id} | Balanceamento estrito verificado (R$ ${valor}).`;
        } else {
          resEl.className = "text-xs font-mono text-rose-400 mt-2";
          resEl.innerText = `Erro contábil: ${tx.message || JSON.stringify(tx)}`;
        }
      } catch (e) {
        resEl.className = "text-xs font-mono text-rose-400 mt-2";
        resEl.innerText = "Falha: " + e;
      }
    }
  </script>
</body>
</html>
"""


@router.get("/dashboard", response_class=HTMLResponse)
async def carregar_dashboard() -> HTMLResponse:
    """Carrega o workbench visual integrado para testes ponta a ponta."""
    return HTMLResponse(content=DASHBOARD_HTML)