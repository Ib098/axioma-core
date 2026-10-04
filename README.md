# Axioma — Deterministic Legal & Financial Engine

Núcleo transacional de alta integridade para governação contabilística, auditoria e gestão de controladoria jurídica.

---

## 1. Princípios Arquiteturais

1. **Determinismo Estrito:** Regras de negócio, cálculos tributários, partilha de honorários e contagem de prazos processuais funcionam sem dependências estocásticas ou aproximações numéricas.
2. **Motor Contabilístico de Partidas Dobradas (*Double-Entry Ledger*):** Toda a operação patrimonial obedece à equação elementar de equilíbrio ($\sum \text{Débitos} = \sum \text{Créditos}$), com suporte obrigatório a precisão decimal arbitrária (`decimal.Decimal`).
3. **Isolamento de Domínio (*Clean Architecture* / DDD):** As entidades de negócio residem puras na camada `domain`, desacopladas de frameworks de apresentação, ORMs ou bibliotecas externas de persistência.
4. **Resistência ao Aprisionamento (*Anti-Lock-in*):** Exposição integral de dados por meio de contratos de API abertos e esquemas fortemente tipados.

---

## 2. Estrutura do Repositório

```text
axioma-core/
├── src/
│   ├── api/             # Camada de transporte HTTP (FastAPI, schemas de entrada/saída)
│   ├── application/     # Casos de uso (Use Cases) e orquestração
│   ├── domain/          # Entidades puras, regras de negócio e validações
│   └── infrastructure/  # Acesso a dados (SQLAlchemy 2.0, PostgreSQL) e serviços externos
└── tests/
    ├── unit/            # Validação determinística de regras isoladas de domínio
    └── integration/     # Testes de persistência e transações com instâncias reais de base de dados