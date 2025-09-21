# coding=utf-8
# !/usr/bin/env python3

import socket
import selectors  # https://docs.python.org/3/library/selectors.html
import select
import types  # Para definir el tipo de datos data
import argparse  # Leer parametros de ejecución
import os  # Obtener ruta y extension
from datetime import datetime, timedelta  # Fechas de los mensajes HTTP
import time  # Timeout conexión
import sys  # sys.exit
import re  # Analizador sintáctico
import logging  # Para imprimir logs

GET_METHOD = "GET"
POST_METHOD = "POST"

BUFSIZE = 8192  # Tamaño máximo del buffer que se puede utilizar
TIMEOUT_CONNECTION = 23  # Timout para la conexión persistente

MAX_ACCESOS = 10
COOKIE = "Cookie"
COOKIE_COUNTER = "cookie_counter_3055"

SERVER = "web.davalf3055.org"
CONTENT_TYPE = "Content-Type"
CONTENT_LENGTH = "Content-Length"
DATE = "Date"
CONNECTION = "Connection"
KEEP_ALIVE = "Keep-Alive"
SET_COOKIE = "Set-Cookie"
MAX_AGE = "Max-Age"
MAX_AGE_TIME = "120"

FIN_LINEA = "\r\n"

PRE_EMAIL = "email="
POST_EMAIL = "%40um.es"

FILE_ERROR_400 = "Error400.html"
FILE_ERROR_403 = "Error403.html"
FILE_ERROR_404 = "Error404.html"
FILE_ERROR_405 = "Error405_Method.html"
FILE_ERROR_505 = "Error505_Unsupported.html"
INDEX = "/index.html"
CORREO_BIEN = "correo_bien.html"
CORREO_MAL = "correo_mal.html"

er_version = re.compile(r'(?<= )HTTP/1.1')
er_metodo = re.compile(r'(GET)|(POST)')
er_url = re.compile(r'/[^ ]*(?= HTTP)')
er_cuerpo = re.compile(r'(?<=\r\n\r\n).*')
er_solicitud = re.compile(r'^\w+ +/[^ \r\n]* +HTTP/1\.1')

# Extensiones admitidas (extension, name in HTTP)
filetypes = {"gif": "image/gif", "jpg": "image/jpg", "jpeg": "image/jpeg", "png": "image/png", "htm": "text/htm",
             "html": "text/html", "css": "text/css", "js": "text/js"}

# Configuración de logging
logging.basicConfig(filename='error.log',
                    level=logging.INFO,
                    format='[%(asctime)s.%(msecs)03d] [%(levelname)-7s] %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S')
with open('error.log', 'w'):
    pass
logger = logging.getLogger()


def enviar_mensaje(cs, data):
    """ Esta función envía datos (data) a través del socket cs
        Devuelve el número de bytes enviados.
    """
    total_bytes_enviados = 0
    while total_bytes_enviados < len(data):
        bytes_enviados = cs.send(data[total_bytes_enviados: total_bytes_enviados + BUFSIZE])
        total_bytes_enviados += bytes_enviados
        if total_bytes_enviados == len(data):
            # Todos los datos enviados
            break

    pass


def recibir_mensaje(cs):
    """ Esta función recibe datos a través del socket cs
        Leemos la información que nos llega. recv() devuelve un string con los datos.
    """

    data = cs.recv(BUFSIZE)
    data = data.decode()
    
    logger.info("\n----------------------\nSolicitud enviada cliente\n--------------------------\n")
    logger.info(data + "\n\n")

    return data


def cerrar_conexion(cs):
    """ Esta función cierra una conexión activa.
    """
    cs.shutdown(socket.SHUT_WR)
    cs.recv(1024)
    pass

# 2.3
def process_cookies(headers, url, webroot, cs):
    """ Esta función procesa la cookie cookie_counter
        1. Se analizan las cabeceras en headers para buscar la cabecera Cookie
        2. Una vez encontrada una cabecera Cookie se comprueba si el valor es cookie_counter
        3. Si no se encuentra cookie_counter , se devuelve 1
        4. Si se encuentra y tiene el valor MAX_ACCESSOS se devuelve MAX_ACCESOS
        5. Si se encuentra y tiene un valor 1 <= x < MAX_ACCESOS se incrementa en 1 y se devuelve el valor
    """

    if url == INDEX:
        for linea in headers:
            if COOKIE_COUNTER in linea:
                partes = linea.partition(";")
                partes = partes[0].partition("=")
                valor = int(partes[2].strip())
                if valor == MAX_ACCESOS:
                    process_cookies_error(webroot, cs)
                    return -1
                else:
                    return valor + 1
        return 1
                
def process_cookies_error(webroot, cs):
    codigo = "Error 403. Forbidden."
    absolute_route = webroot + FILE_ERROR_403
    resource_size = os.stat(absolute_route).st_size
    extension = "html"
    response = crear_mensaje_cabeceras(codigo, resource_size, extension, None)
    enviar_mensaje(cs, response)
    enviar_mensaje_datos(resource_size, absolute_route, cs)
    pass

def crear_mensaje_cabeceras(codigo, resource_size, extension, cookie_valor):
    response = ""

    # INDICE

    response += "HTTP/1.1 " + codigo + FIN_LINEA

    # CABECERA

    response += DATE + ": " + datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT') + FIN_LINEA
    response += "Server: " + SERVER + FIN_LINEA
    response += CONTENT_LENGTH + ": " + str(resource_size) + FIN_LINEA
    response += KEEP_ALIVE + ": timeout=" + str(TIMEOUT_CONNECTION) + ", max=" + str(3 + 0 + 5 + 5 + 10) + FIN_LINEA
    response += CONNECTION + ": " + KEEP_ALIVE + FIN_LINEA
    response += CONTENT_TYPE + ": " + extension + FIN_LINEA
    if cookie_valor is not None:
        response += SET_COOKIE + ": " + COOKIE_COUNTER + "=" + str(cookie_valor) + ";" + MAX_AGE + "=" + MAX_AGE_TIME + FIN_LINEA

    response += FIN_LINEA

    logger.info("\n-------------------\nCabecera enviada servidor\n---------------------------\n")
    logger.info(response)

    return response.encode()


def enviar_mensaje_datos(resource_size, absolute_route, cs):
    # DATA

    print("Enviar mensaje datos: " + str(absolute_route))
    try:
        with open(absolute_route, 'rb') as f:
            while resource_size > 0:
                resource_size -= BUFSIZE
                enviar_mensaje(cs, f.read(BUFSIZE))
                

    except IOError:
        print("Error al abrir o leer el archivo.")
        print(resource_size)



def guardar_cabecera(lineas):
    cabecera = []
    for i in range(1, len(lineas)):
        linea = lineas[i]
        if linea == "\r":
            break
        else:
            cabecera.append(linea)
    return cabecera

def procesar_solicitud(solicitud, webroot, cs):
    if not re.search(er_solicitud, solicitud):
        codigo = "400 Bad Request"
        absolute_route = webroot + FILE_ERROR_400
        resource_size = os.stat(absolute_route).st_size
        extension = "html"
        response = crear_mensaje_cabeceras(codigo, resource_size, extension, None)
        enviar_mensaje(cs, response)
        enviar_mensaje_datos(resource_size, absolute_route, cs)
        return False
    return True
    

def procesar_version(solicitud, webroot, cs):
     if not re.search(er_version, solicitud):
        print("Unsupported version. Needed HTTP/1.1. " + solicitud) 
        codigo = "505 HTTP Version Not Supported."
        absolute_route = webroot + FILE_ERROR_505
        resource_size = os.stat(absolute_route).st_size
        extension = "html"
        response = crear_mensaje_cabeceras(codigo, resource_size, extension, None)
        enviar_mensaje(cs, response)
        enviar_mensaje_datos(resource_size, absolute_route, cs)
        return False
     return True
  
def procesar_metodo(solicitud, webroot, cs):
    metodo = re.search(er_metodo, solicitud)
    if not metodo:
        codigo = "405 Method Not Allowed."
        absolute_route = webroot + FILE_ERROR_405
        resource_size = os.stat(absolute_route).st_size
        extension = "html"
        response = crear_mensaje_cabeceras(codigo, resource_size, extension, None)
        enviar_mensaje(cs, response)
        enviar_mensaje_datos(resource_size, absolute_route, cs)
        return None
    return metodo.group()

def procesar_url(solicitud, webroot, cs):

    url = ""
    url_sinParametros = ""

    url = re.search(er_url, solicitud)
    if not url:
        print("Error 404. Not Found.") 
        codigo = "Error 404. Not Found."
        absolute_route = webroot + FILE_ERROR_404
        resource_size = os.stat(absolute_route).st_size
        extension = "html"
        response = crear_mensaje_cabeceras(codigo, resource_size, extension, None)
        enviar_mensaje(cs, response)
        enviar_mensaje_datos(resource_size, absolute_route, cs)
        return None
    else:
        url = url.group()
        for i in url:
            if i == "?":
                break
            else:
                url_sinParametros += i
        if url_sinParametros == "/":
            url_sinParametros = "/index.html"
    return url_sinParametros

# 2.1

def existe_fichero(absolute_route, webroot, cs):
    if not os.path.isfile(absolute_route):
        codigo = "Error 404. Not Found."
        absolute_route = webroot + FILE_ERROR_404
        resource_size = os.stat(absolute_route).st_size
        extension = "html"
        response = crear_mensaje_cabeceras(codigo, resource_size, extension, None)
        enviar_mensaje(cs, response)
        enviar_mensaje_datos(resource_size, absolute_route, cs)
        return False
    return True

def process_web_request(cs, webroot):
    """ Procesamiento principal de los mensajes recibidos.
        Típicamente se seguirá un procedimiento similar al siguiente (aunque el alumno puede modificarlo si lo desea)

        * Bucle para esperar hasta que lleguen datos en la red a través del socket cs con select()


            * Se comprueba si hay que cerrar la conexión por exceder TIMEOUT_CONNECTION segundos
              sin recibir ningún mensaje o hay datos. Se utiliza select.select

            * Si no es por timeout y hay datos en el socket cs.
                * Leer los datos con recv.
                * Analizar que la línea de solicitud y comprobar está bien formateada según HTTP 1.1
                    * Devuelve una lista con los atributos de las cabeceras.
                    * Comprobar si la versión de HTTP es 1.1
                    * Comprobar si es un método GET o POST. Si no devolver un error Error 405 "Method Not Allowed".
                    * Leer URL y eliminar parámetros si los hubiera
                    * Comprobar si el recurso solicitado es /, En ese caso el recurso es index.html
                    * Construir la ruta absoluta del recurso (webroot + recurso solicitado)
                    * Comprobar que el recurso (fichero) existe, si no devolver Error 404 "Not found"
                    * Analizar las cabeceras. Imprimir cada cabecera y su valor. Si la cabecera es Cookie comprobar
                      el valor de cookie_counter para ver si ha llegado a MAX_ACCESOS.
                      Si se ha llegado a MAX_ACCESOS devolver un Error "403 Forbidden"
                    * Obtener el tamaño del recurso en bytes.
                    * Extraer extensión para obtener el tipo de archivo. Necesario para la cabecera Content-Type
                    * Preparar respuesta con código 200. Construir una respuesta que incluya: la línea de respuesta y
                      las cabeceras Date, Server, Connection, Set-Cookie (para la cookie cookie_counter),
                      Content-Length y Content-Type.
                    * Leer y enviar el contenido del fichero a retornar en el cuerpo de la respuesta.
                    * Se abre el fichero en modo lectura y modo binario
                        * Se lee el fichero en bloques de BUFSIZE bytes (8KB)
                        * Cuando ya no hay más información para leer, se corta el bucle

            * Si es por timeout, se cierra el socket tras el período de persistencia.
                * NOTA: Si hay algún error, enviar una respuesta de error con una pequeña página HTML que informe del error.
    """
    
    while True:
        rlist = []
        socket_list = [cs]
        rlist, [], [] = select.select(socket_list, [], [], TIMEOUT_CONNECTION)
        if not rlist:
            print("Cerrada por timeout")
            break
        else:
            data = recibir_mensaje(cs)
            if data=="":
                print("Cliente cerrado")
                break
            lineas = data.split("\n")

            # Procesamiento de solicitud
            solicitud = lineas[0]

            if procesar_solicitud(solicitud, webroot, cs) == False: break
            if procesar_version(solicitud, webroot, cs) == False: break

            metodo = procesar_metodo(solicitud, webroot, cs)
            if metodo == None: break

            url_sinParametros = procesar_url(solicitud, webroot, cs)
            if url_sinParametros == None: break

            absolute_route = webroot + url_sinParametros

            if metodo == GET_METHOD:
                if existe_fichero(absolute_route, webroot, cs) == False: break
                cabecera = guardar_cabecera(lineas)
                cookie_valor = process_cookies(cabecera, url_sinParametros, webroot, cs)
                if cookie_valor == -1: break
                # Comprobar tamano del recurso
                resource_size = os.stat(absolute_route).st_size
                # Comprobar extension
                file = os.path.basename(absolute_route)
                partes = file.partition(".")
                extension = partes[2]

                response = crear_mensaje_cabeceras("200 OK", resource_size, extension, cookie_valor)
                enviar_mensaje(cs, response)
                enviar_mensaje_datos(resource_size, absolute_route, cs)
        
            elif metodo == POST_METHOD:
                cuerpo = re.search(er_cuerpo, data).group()
                cabecera = guardar_cabecera(lineas)
                cookie_valor = process_cookies(cabecera, url_sinParametros, webroot, cs)
                if cuerpo.startswith(PRE_EMAIL) and cuerpo.endswith(POST_EMAIL) and cuerpo != PRE_EMAIL+POST_EMAIL:
                    codigo = "200 OK"
                    absolute_route = webroot + CORREO_BIEN
                else:
                    codigo = "400 BAD REQUEST"
                    absolute_route = webroot + CORREO_MAL
                resource_size = os.stat(absolute_route).st_size
                extension = "html"
                response = crear_mensaje_cabeceras(codigo, resource_size, extension, cookie_valor)
                enviar_mensaje(cs, response)
                enviar_mensaje_datos(resource_size, absolute_route, cs)

def main():
    """ Función principal del servidor
    """

    try:

        # Argument parser para obtener la ip y puerto de los parámetros de ejecución del programa. IP por defecto 0.0.0.0
        parser = argparse.ArgumentParser()
        parser.add_argument("-p", "--port", help="Puerto del servidor", type=int, required=True)
        parser.add_argument("-ip", "--host", help="Dirección IP del servidor o localhost", required=True)
        parser.add_argument("-wb", "--webroot",
                            help="Directorio base desde donde se sirven los ficheros (p.ej. /home/user/mi_web)")
        parser.add_argument('--verbose', '-v', action='store_true', help='Incluir mensajes de depuración en la salida')
        args = parser.parse_args()

        if args.verbose:
            logger.setLevel(logging.DEBUG)

        #logger.info('Enabling server in address {} and port {}.'.format(args.host, args.port))
        print('Enabling server in address {} and port {}.'.format(args.host, args.port))

        #logger.info("Serving files from {}".format(args.webroot))
        print("Serving files from {}".format(args.webroot))

        """ Funcionalidad a realizar
        * Crea un socket TCP (SOCK_STREAM)
        * Permite reusar la misma dirección previamente vinculada a otro proceso. Debe ir antes de sock.bind
        * Vinculamos el socket a una IP y puerto elegidos

        * Escucha conexiones entrantes

        * Bucle infinito para mantener el servidor activo indefinidamente
            - Aceptamos la conexión

            - Creamos un proceso hijo

            - Si es el proceso hijo se cierra el socket del padre y procesar la petición con process_web_request()

            - Si es el proceso padre cerrar el socket que gestiona el hijo.
        """

        socketPadre = socket.socket(socket.AF_INET, socket.SOCK_STREAM, 0)
        socketPadre.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)

        if socketPadre.bind((args.host, args.port)) == -1:
            print("No ha sido posible linkar el socket")

        socketPadre.listen()

        while True:
            socketHijo, addr = socketPadre.accept()

            if os.fork() != 0:
                socketHijo.close()
            else:
                socketPadre.close()
                process_web_request(socketHijo, args.webroot)
                socketHijo.close()
                os._exit(0)





    except KeyboardInterrupt:
        True


if __name__ == "__main__":
    main()
