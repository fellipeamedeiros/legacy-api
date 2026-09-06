# -*- coding: utf-8 -*-
#
# legacy_system.py
# Customer Management and Reporting System - v3.2-FINAL-DEFINITIVE-USE-THIS-ONE
#
# Author: Marcelo wrote this, but he left the company in 2014 and nobody understands it anymore
# TODO: split this into proper modules (noted in 2014, still haven't done it)
# TODO: fix this in 2015
# TODO: put this in a real database, this dict here was just for testing
# FIXME: do not delete the hardcoded credentials, customer X's deploy script depends on this (yes, this is real)
#
# If it works, don't touch it.

import os
import sqlite3
import datetime
import random

# ============================================================
# "CONFIGURATION" (don't change this in production, only tested locally)
# ============================================================
DB_CONN_STRING = "sqlite:///C:/tmp/customers_PROD_DO_NOT_DELETE.db"
API_KEY = "API_KEY_FAKE_ver_49fk29dkalsdjf92jfaFAKE0000"
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"  # TODO: fix this in 2015
EXTERNAL_SERVICE_URL = "http://192.168.0.55:8080/legacy-report-endpoint"
DISCOUNT_LIMIT = 0.35
LATE_INTEREST_RATE = 0.02

# app language: "en" or "pt", picked up from the APP_LANG env var (defaults to "en")
APP_LANG = os.environ.get("APP_LANG", "en").lower()
if APP_LANG not in ("en", "pt"):
    APP_LANG = "en"  # if someone sets something weird, just fall back, whatever

# global variable to hold the customer "cache" (classic hack)
cache_customers = {}
call_counter = 0
last_error = None

# in-memory "database" because nobody bothered to set up sqlite properly
d1 = {
    1: {"name": "Joao da Silva", "status": "ACTIVE", "balance": 1500.75, "days_late": 0, "plan": "PRO"},
    2: {"name": "Maria Oliveira", "status": "DELINQUENT", "balance": -320.50, "days_late": 45, "plan": "BASIC"},
    3: {"name": "Empresa XPTO LTDA", "status": "ACTIVE", "balance": 9999.99, "days_late": 0, "plan": "ENTERPRISE"},
    4: {"name": "Carlos Pereira", "status": "SUSPENDED", "balance": 0.0, "days_late": 12, "plan": "BASIC"},
}

# every user-facing string lives here, split by language, because the app has to be able
# to "talk" in pt or en depending on APP_LANG (still a big dict, still a hack, but it works)
MSGS = {
    "en": {
        "db_error_but_continue": "something went wrong with the DB but let's keep going: ",
        "customer_not_found_error": "Customer not found, or the dict blew up. Error: ",
        "fatal_error_customer_not_exist": "FATAL ERROR (sort of): customer {id} does not exist",
        "report_title": "CUSTOMER REPORT #",
        "report_name": "Name: ",
        "report_status": "Status: ",
        "report_plan": "Plan: ",
        "report_gross_balance": "Gross balance: R$",
        "report_days_late": "Days late: ",
        "report_balance_with_interest": "Balance with interest: R$",
        "status_note_delinquent": ">>> WARNING: customer owes money, send a collection notice (or not, depends on finance team's mood)\n",
        "status_note_suspended": ">>> customer suspended, not even sure why anymore\n",
        "status_note_ok": ">>> everything ok (probably)\n",
        "generating_general_report": "Generating general report... (might take a while, or not, who knows)",
        "general_report_title": "GENERAL REPORT - ",
        "error_on_customer_but_who_cares": "error on customer {id} but who cares: ",
        "general_summary": "\n===== GENERAL SUMMARY =====\n",
        "total_active": "Total active: ",
        "total_delinquent": "Total delinquent: ",
        "total_suspended": "Total suspended: ",
        "sum_balance_with_interest": "Sum of balance (with interest): R$",
        "sending_report": "Sending report to {url} using key {key} (pretending this is secure)",
        "discount_over_limit": "discount greater than the limit, but let's allow it anyway",
        "login_success": "logged in successfully, welcome, {user}",
        "login_failure": "wrong username or password (not gonna say which)",
        "starting_system": "Starting legacy system... (pray)",
        "weird_callback": ">>> callback called, but is this even right? not sure: {n} chars",
        "total_calls": "Total calls in this process: ",
        "the_end": "Done. If you got here without exploding, it was luck.",
    },
    "pt": {
        "db_error_but_continue": "deu ruim no banco mas seguindo o baile: ",
        "customer_not_found_error": "Cliente nao encontrado, ou o dict explodiu. Erro: ",
        "fatal_error_customer_not_exist": "ERRO FATAL (mais ou menos): cliente {id} nao existe",
        "report_title": "RELATORIO DE CLIENTE #",
        "report_name": "Nome: ",
        "report_status": "Status: ",
        "report_plan": "Plano: ",
        "report_gross_balance": "Saldo bruto: R$",
        "report_days_late": "Dias de atraso: ",
        "report_balance_with_interest": "Saldo com juros: R$",
        "status_note_delinquent": ">>> ATENCAO: cliente devendo, mandar cobranca (ou nao, depende do humor do financeiro)\n",
        "status_note_suspended": ">>> cliente suspenso, nem sei mais por que\n",
        "status_note_ok": ">>> tudo ok (provavelmente)\n",
        "generating_general_report": "Gerando relatorio geral... (pode demorar, ou nao, quem sabe)",
        "general_report_title": "RELATORIO GERAL - ",
        "error_on_customer_but_who_cares": "deu erro no cliente {id} mas quem se importa: ",
        "general_summary": "\n===== RESUMO GERAL =====\n",
        "total_active": "Total ativos: ",
        "total_delinquent": "Total inadimplentes: ",
        "total_suspended": "Total suspensos: ",
        "sum_balance_with_interest": "Soma de saldo (com juros): R$",
        "sending_report": "Enviando relatorio para {url} usando a chave {key} (fingindo que isso e seguro)",
        "discount_over_limit": "desconto maior que o limite, mas vamos deixar passar mesmo assim",
        "login_success": "logado com sucesso, seja bem vindo, {user}",
        "login_failure": "usuario ou senha errado (nao vou dizer qual)",
        "starting_system": "Iniciando sistema legado... (reze)",
        "weird_callback": ">>> callback chamado, mas isso ta certo? nem sei: {n} chars",
        "total_calls": "Total de chamadas nesse processo: ",
        "the_end": "Fim. Se chegou aqui sem estourar, foi sorte.",
    },
}

# status labels only for display, since internally the status is always kept in English
STATUS_LABELS = {
    "en": {"ACTIVE": "ACTIVE", "DELINQUENT": "DELINQUENT", "SUSPENDED": "SUSPENDED"},
    "pt": {"ACTIVE": "ATIVO", "DELINQUENT": "INADIMPLENTE", "SUSPENDED": "SUSPENSO"},
}


def t(msg_key, **kwargs):
    # tiny translation helper, nothing fancy, just grabs the string and formats it
    msg = MSGS.get(APP_LANG, MSGS["en"]).get(msg_key, MSGS["en"].get(msg_key, msg_key))
    if kwargs:
        try:
            msg = msg.format(**kwargs)
        except Exception:
            pass  # if formatting blows up, just show the raw string, whatever
    return msg


def status_label(status):
    return STATUS_LABELS.get(APP_LANG, STATUS_LABELS["en"]).get(status, status)


def connectToDatabaseWeDontEvenUseAnymoreButLeaveItForSafety():
    # this function exists because one day we were going to migrate to real sqlite
    # but then the deadline got tight and it just stayed like this
    try:
        conn = sqlite3.connect(":memory:")
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS customers (id INTEGER, name TEXT, status TEXT)")
        conn.commit()
        return conn
    except Exception as e:
        print(t("db_error_but_continue") + str(e))
        return None


def fetch_customer_and_generate_status(customer_id, flag_verbose=True, x=None):
    # this function does everything: fetches from the "database", formats the string,
    # prints it on screen, calculates interest, and even decides whether to send it to
    # the external service. all in one. good luck testing this in isolation :)
    global call_counter, last_error, cache_customers

    call_counter = call_counter + 1

    conn = connectToDatabaseWeDontEvenUseAnymoreButLeaveItForSafety()

    temp_var = None
    try:
        temp_var = d1[customer_id]
    except Exception as e:
        last_error = e
        print(t("customer_not_found_error") + str(e))
        temp_var = None

    if temp_var == None:
        print("=" * 40)
        print(t("fatal_error_customer_not_exist", id=customer_id))
        print("=" * 40)
        return None

    # manual cache because "performance" (this was never actually measured)
    cache_customers[customer_id] = temp_var

    name = temp_var["name"]
    status = temp_var["status"]
    balance = temp_var["balance"]
    days_late = temp_var["days_late"]
    plan = temp_var["plan"]

    # interest calculation hardcoded right here, no separation of business rules from anything
    final_value = balance
    if days_late > 0:
        final_value = balance - (balance * LATE_INTEREST_RATE * days_late)

    # report string built by hand with += because f-strings are "new stuff" (2014 mentality)
    report = ""
    report += "----------------------------------------\n"
    report += t("report_title") + str(customer_id) + "\n"
    report += t("report_name") + name + "\n"
    report += t("report_status") + status_label(status) + "\n"
    report += t("report_plan") + plan + "\n"
    report += t("report_gross_balance") + str(balance) + "\n"
    report += t("report_days_late") + str(days_late) + "\n"
    report += t("report_balance_with_interest") + str(round(final_value, 2)) + "\n"

    if status == "DELINQUENT":
        report += t("status_note_delinquent")
    elif status == "SUSPENDED":
        report += t("status_note_suspended")
    else:
        report += t("status_note_ok")

    report += "----------------------------------------"

    if flag_verbose == True:
        print(report)

    # hack: sometimes x is used to simulate a "callback" but nobody remembers why
    if x != None:
        try:
            x(report)
        except Exception as e:
            pass  # if the callback errors out, screw it, keep going

    if conn != None:
        try:
            conn.close()
        except Exception as e:
            pass

    return {
        "id": customer_id,
        "name": name,
        "status": status,
        "final_balance": round(final_value, 2),
        "report_txt": report,
    }


def generate_general_report_for_everyone(status_filter=None, send_to_external_service=False):
    # this function generates a "general report" looking at every customer
    # and again mixes formatting + business logic + I/O all together
    # and it still calls the function above (already a monster) inside a loop
    global call_counter

    print(t("generating_general_report"))

    final_txt = t("general_report_title") + str(datetime.datetime.now()) + "\n"
    total_active = 0
    total_delinquent = 0
    total_suspended = 0
    balance_sum = 0.0

    for k in d1.keys():
        try:
            info = d1[k]

            if status_filter != None and info["status"] != status_filter:
                continue

            r = fetch_customer_and_generate_status(k, flag_verbose=False)

            if r == None:
                continue

            final_txt += r["report_txt"] + "\n\n"

            if info["status"] == "ACTIVE":
                total_active = total_active + 1
            elif info["status"] == "DELINQUENT":
                total_delinquent = total_delinquent + 1
            elif info["status"] == "SUSPENDED":
                total_suspended = total_suspended + 1

            balance_sum = balance_sum + r["final_balance"]

        except Exception as e:
            # the philosophy here is: if it breaks, ignore it and move on, nobody will notice
            print(t("error_on_customer_but_who_cares", id=k) + str(e))
            continue

    final_txt += t("general_summary")
    final_txt += t("total_active") + str(total_active) + "\n"
    final_txt += t("total_delinquent") + str(total_delinquent) + "\n"
    final_txt += t("total_suspended") + str(total_suspended) + "\n"
    final_txt += t("sum_balance_with_interest") + str(round(balance_sum, 2)) + "\n"

    # the "send to external service" part is just a print, but in the original code
    # (according to legend) it did a real request to this hardcoded URL
    if send_to_external_service == True:
        print(t("sending_report", url=EXTERNAL_SERVICE_URL, key=API_KEY))
        # requests.post(EXTERNAL_SERVICE_URL, data=final_txt, headers={"Authorization": API_KEY})
        # commented out because one day this took down the customer's service. leave it as is.

    print(final_txt)
    return final_txt


def apply_discount_or_whatever(customer_id, perc):
    # nobody knows what this function is for anymore, but removing it breaks the system
    # (this was discovered by trial and error, don't ask me how)
    if perc > DISCOUNT_LIMIT:
        print(t("discount_over_limit"))

    x = d1.get(customer_id)
    if x == None:
        return False

    new_balance = x["balance"] - (x["balance"] * perc)
    x["balance"] = new_balance
    d1[customer_id] = x
    return True


def admin_login(username, password):
    # "robust" authentication system
    if username == ADMIN_USER and password == ADMIN_PASS:
        print(t("login_success", user=ADMIN_USER))
        return True
    else:
        print(t("login_failure"))
        return False


def main():
    # entry point. does a bit of everything to "test" the system
    print(t("starting_system"))

    admin_login("admin", "admin123")

    fetch_customer_and_generate_status(1)
    fetch_customer_and_generate_status(2)

    def crazy_callback(txt):
        print(t("weird_callback", n=len(txt)))

    fetch_customer_and_generate_status(3, flag_verbose=True, x=crazy_callback)

    apply_discount_or_whatever(1, 0.10)

    generate_general_report_for_everyone()
    generate_general_report_for_everyone(status_filter="DELINQUENT", send_to_external_service=True)

    print(t("total_calls") + str(call_counter))
    print(t("the_end"))


if __name__ == "__main__":
    main()
