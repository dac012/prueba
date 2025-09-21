# coding=utf-8
#!/usr/bin/env python3

import re           # Analizador sintáctico


er_version = re.compile(r'(?<= )HTTP/1.1')
er_metodo = re.compile(r'(GET)|(POST).*')
er_url = re.compile(r'/[^ ]*')
er_cuerpo = re.compile(r'(?<=\r\n\r\n).*')
er_solicitud = re.compile(r'^(GET|POST)\s+/[^ \r\n]*\s+HTTP/1\.1\r\n$')

BUFSIZE = 8192 # Tamaño máximo del buffer que se puede utilizar
TIMEOUT_CONNECTION = 20 # Timout para la conexión persistente
MAX_ACCESOS = 10
COOKIE = "Cookie"
COOKIE_COUNTER = "cookie_counter_3055"


def process_cookies(headers):
    """ Esta función procesa la cookie cookie_counter
        1. Se analizan las cabeceras en headers para buscar la cabecera Cookie
        2. Una vez encontrada una cabecera Cookie se comprueba si el valor es cookie_counter
        3. Si no se encuentra cookie_counter , se devuelve 1
        4. Si se encuentra y tiene el valor MAX_ACCESSOS se devuelve MAX_ACCESOS
        5. Si se encuentra y tiene un valor 1 <= x < MAX_ACCESOS se incrementa en 1 y se devuelve el valor
    """

    for linea in headers:
        if COOKIE in linea:
            if COOKIE_COUNTER in linea:
                partes = linea.partition("=")
                valor = int(partes[2].strip())
                if valor >= MAX_ACCESOS:
                    return MAX_ACCESOS
                else:
                    return valor + 1
            else:
                return 1
    pass

def main():
    # data = "GET /index.html?holaadios?dfas HTTP/1.1\r\nHost: www-net.cs.umass.edu\r\nUser-Agent: Firefox/3.6.10\r\nAccept: text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8\r\nCookie: hola\r\nConnection: keep-alive\r\n\r\nsoy el cuerpo del mensaje"
    # url_sinParametros = ""
    # while True:
    #     lineas = data.split("\n")
            
    #     # Procesamiento de solicitud
    #     solicitud = lineas[0]
    #     if not re.search(er_version, solicitud):
    #         print(re.search(er_version, solicitud))
    #         print("Unsupported version. Needed HTTP/1.1.\n")
    #         break
    #     if not re.search(er_metodo, solicitud):
    #         print("Error 404 \"Not found\".\n")
    #         break
    #     url = re.search(er_url, solicitud)
    #     if not url:
    #         print("Url not found.\n")
    #         break
    #     else:
    #         url = url.group()
    #         for i in url:
    #             if i == "?":
    #                 break
    #             else:
    #                 url_sinParametros += i
    #         if url_sinParametros == "/":
    #             url_sinParametros = "/index.html"

    #     print("If del cuerpo:")
    #     if re.search(er_cuerpo, data):
    #         print("Ahora viene el cuerpo:")
    #         print(re.search(er_cuerpo, data).group())

    #     if re.search(er_version, ""):
    #         print("ERROR")
            
    #     # Guardar lineas de cabecera
    #     cabecera = []    
    #     for i in range(1, len(lineas)):
    #         linea = lineas[i]
    #         if linea == "\r":
    #             break
    #         else:
    #             cabecera.append(linea)
    #             #print(linea)
    #     # Procesar cookies
    #     process_cookies(cabecera)
    #     break
    solicitud = "GET / HTTP/1.1\r\n"
    x = re.search(er_solicitud, solicitud)
    if not x:
        print("no")
    else:
        print("si")
        x.group()

if __name__== "__main__":
    main()