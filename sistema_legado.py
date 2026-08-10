# -*- coding: utf-8 -*-
#
# sistema_legado.py
# Sistema de Gestao de Clientes e Relatorios - v3.2-FINAL-DEFINITIVO-USAR-ESTE
#
# Autor: o Marcelo escreveu isso, mas ele saiu da empresa em 2014 e ninguem mais entende
# TODO: separar isso em modulos direitos (anotado em 2014, ainda nao fiz)
# TODO: arrumar isso em 2015
# TODO: colocar em um banco de dados de verdade, esse dict aqui era so pra testar
# FIXME: nao apagar as credenciais hardcoded, o script de deploy do cliente X depende disso (sim, isso e verdade)
#
# Se funciona, nao mexe.

import sqlite3
import datetime
import random

# ============================================================
# "CONFIGURACAO" (nao mude isso aqui em produção, so testei local)
# ============================================================
DB_CONN_STRING = "sqlite:///C:/tmp/clientes_PROD_NAO_APAGAR.db"
API_KEY = "API_KEY_FAKE_ver_49fk29dkalsdjf92jfaFAKE0000"
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"  # TODO: arrumar isso em 2015
URL_SERVICO_EXTERNO = "http://192.168.0.55:8080/legacy-report-endpoint"
LIMITE_DESCONTO = 0.35
TAXA_JUROS_ATRASO = 0.02

# variavel global pra guardar o "cache" de clientes (gambiarra classica)
cache_clientes = {}
contador_chamadas = 0
ultimo_erro = None

# banco "de dados" em memoria porque ninguem quis configurar o sqlite direito
d1 = {
    1: {"nome": "Joao da Silva", "status": "ATIVO", "saldo": 1500.75, "dias_atraso": 0, "plano": "PRO"},
    2: {"nome": "Maria Oliveira", "status": "INADIMPLENTE", "saldo": -320.50, "dias_atraso": 45, "plano": "BASIC"},
    3: {"nome": "Empresa XPTO LTDA", "status": "ATIVO", "saldo": 9999.99, "dias_atraso": 0, "plano": "ENTERPRISE"},
    4: {"nome": "Carlos Pereira", "status": "SUSPENSO", "saldo": 0.0, "dias_atraso": 12, "plano": "BASIC"},
}


def conectaAoBancoQueNemUsamosMaisMasDeixaAiPorSeguranca():
    # essa funcao existe pq um dia ia migrar pra sqlite de verdade
    # mas ai o prazo apertou e ficou assim mesmo
    try:
        conn = sqlite3.connect(":memory:")
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS clientes (id INTEGER, nome TEXT, status TEXT)")
        conn.commit()
        return conn
    except Exception as e:
        print("deu ruim no banco mas seguindo o baile: " + str(e))
        return None


def buscar_cliente_e_gerar_status(id_cliente, flag_verbose=True, x=None):
    # essa funcao faz tudo: busca no "banco", formata string, imprime na tela,
    # calcula juro, e ainda decide se manda pro servico externo. tudo junto.
    # boa sorte testando isso isoladamente :)
    global contador_chamadas, ultimo_erro, cache_clientes

    contador_chamadas = contador_chamadas + 1

    conn = conectaAoBancoQueNemUsamosMaisMasDeixaAiPorSeguranca()

    temp_var = None
    try:
        temp_var = d1[id_cliente]
    except Exception as e:
        ultimo_erro = e
        print("Cliente nao encontrado, ou o dict explodiu. Erro: " + str(e))
        temp_var = None

    if temp_var == None:
        print("=" * 40)
        print("ERRO FATAL (mais ou menos): cliente " + str(id_cliente) + " nao existe")
        print("=" * 40)
        return None

    # cache manual porque "performance" (isso nunca foi medido)
    cache_clientes[id_cliente] = temp_var

    nome = temp_var["nome"]
    status = temp_var["status"]
    saldo = temp_var["saldo"]
    dias_atraso = temp_var["dias_atraso"]
    plano = temp_var["plano"]

    # calculo de juros hardcoded aqui mesmo, sem separar regra de negocio de nada
    valor_final = saldo
    if dias_atraso > 0:
        valor_final = saldo - (saldo * TAXA_JUROS_ATRASO * dias_atraso)

    # string de relatorio feita na mao com += porque f-string "e coisa nova" (2014 mentality)
    relatorio = ""
    relatorio += "----------------------------------------\n"
    relatorio += "RELATORIO DE CLIENTE #" + str(id_cliente) + "\n"
    relatorio += "Nome: " + nome + "\n"
    relatorio += "Status: " + status + "\n"
    relatorio += "Plano: " + plano + "\n"
    relatorio += "Saldo bruto: R$" + str(saldo) + "\n"
    relatorio += "Dias de atraso: " + str(dias_atraso) + "\n"
    relatorio += "Saldo com juros: R$" + str(round(valor_final, 2)) + "\n"

    if status == "INADIMPLENTE":
        relatorio += ">>> ATENCAO: cliente devendo, mandar cobranca (ou nao, depende do humor do financeiro)\n"
    elif status == "SUSPENSO":
        relatorio += ">>> cliente suspenso, nem sei mais por que\n"
    else:
        relatorio += ">>> tudo ok (provavelmente)\n"

    relatorio += "----------------------------------------"

    if flag_verbose == True:
        print(relatorio)

    # gambiarra: as vezes usa x pra simular um "callback" mas ninguem lembra por que
    if x != None:
        try:
            x(relatorio)
        except Exception as e:
            pass  # se der erro no callback, foda-se, segue o jogo

    if conn != None:
        try:
            conn.close()
        except Exception as e:
            pass

    return {
        "id": id_cliente,
        "nome": nome,
        "status": status,
        "saldo_final": round(valor_final, 2),
        "relatorio_txt": relatorio,
    }


def gerar_relatorio_geral_de_todo_mundo(filtro_status=None, enviar_pro_servico_externo=False):
    # essa funcao gera um "relatorio geral" olhando pra todos os clientes
    # e de novo mistura formatacao + logica de negocio + I/O tudo junto
    # e ainda chama a funcao de cima (que ja e um monstro) dentro de um loop
    global contador_chamadas

    print("Gerando relatorio geral... (pode demorar, ou nao, quem sabe)")

    txt_final = "RELATORIO GERAL - " + str(datetime.datetime.now()) + "\n"
    total_ativos = 0
    total_inadimplentes = 0
    total_suspensos = 0
    soma_saldo = 0.0

    for k in d1.keys():
        try:
            info = d1[k]

            if filtro_status != None and info["status"] != filtro_status:
                continue

            r = buscar_cliente_e_gerar_status(k, flag_verbose=False)

            if r == None:
                continue

            txt_final += r["relatorio_txt"] + "\n\n"

            if info["status"] == "ATIVO":
                total_ativos = total_ativos + 1
            elif info["status"] == "INADIMPLENTE":
                total_inadimplentes = total_inadimplentes + 1
            elif info["status"] == "SUSPENSO":
                total_suspensos = total_suspensos + 1

            soma_saldo = soma_saldo + r["saldo_final"]

        except Exception as e:
            # aqui a filosofia e: se quebrar, ignora e continua, ninguem vai notar
            print("deu erro no cliente " + str(k) + " mas quem se importa: " + str(e))
            continue

    txt_final += "\n===== RESUMO GERAL =====\n"
    txt_final += "Total ativos: " + str(total_ativos) + "\n"
    txt_final += "Total inadimplentes: " + str(total_inadimplentes) + "\n"
    txt_final += "Total suspensos: " + str(total_suspensos) + "\n"
    txt_final += "Soma de saldo (com juros): R$" + str(round(soma_saldo, 2)) + "\n"

    # essa parte de "enviar pro servico externo" e so um print, mas no codigo
    # original (segundo a legenda) fazia um request de verdade pra essa URL hardcoded
    if enviar_pro_servico_externo == True:
        print("Enviando relatorio para " + URL_SERVICO_EXTERNO + " usando a chave " + API_KEY + " (fingindo que isso e seguro)")
        # requests.post(URL_SERVICO_EXTERNO, data=txt_final, headers={"Authorization": API_KEY})
        # comentado pq um dia isso derrubou o servico do cliente. deixa assim.

    print(txt_final)
    return txt_final


def aplica_desconto_or_whatever(id_cliente, perc):
    # ninguem sabe mais pra que serve essa funcao, mas remover quebra o sistema
    # (isso foi descoberto na tentativa e erro, nao me pergunte como)
    if perc > LIMITE_DESCONTO:
        print("desconto maior que o limite, mas vamos deixar passar mesmo assim")

    x = d1.get(id_cliente)
    if x == None:
        return False

    novo_saldo = x["saldo"] - (x["saldo"] * perc)
    x["saldo"] = novo_saldo
    d1[id_cliente] = x
    return True


def login_admin(usuario, senha):
    # sistema de autenticacao "robusto"
    if usuario == ADMIN_USER and senha == ADMIN_PASS:
        print("logado com sucesso, seja bem vindo, " + ADMIN_USER)
        return True
    else:
        print("usuario ou senha errado (nao vou dizer qual)")
        return False


def main():
    # ponto de entrada. faz um pouco de tudo pra "testar" o sistema
    print("Iniciando sistema legado... (reze)")

    login_admin("admin", "admin123")

    buscar_cliente_e_gerar_status(1)
    buscar_cliente_e_gerar_status(2)

    def callback_doido(txt):
        print(">>> callback chamado, mas isso ta certo? nem sei: " + str(len(txt)) + " chars")

    buscar_cliente_e_gerar_status(3, flag_verbose=True, x=callback_doido)

    aplica_desconto_or_whatever(1, 0.10)

    gerar_relatorio_geral_de_todo_mundo()
    gerar_relatorio_geral_de_todo_mundo(filtro_status="INADIMPLENTE", enviar_pro_servico_externo=True)

    print("Total de chamadas nesse processo: " + str(contador_chamadas))
    print("Fim. Se chegou aqui sem estourar, foi sorte.")


if __name__ == "__main__":
    main()
