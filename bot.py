import os
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from estados import *
from datos import productos, metodos_envio, metodos_pago
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
usuarios = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    usuarios[chat_id] = {
        "estado": ESPERANDO_PRODUCTO,
        "producto": None,
        "envio": None,
        "pago": None
    }
    catalogo = "Bienvenido a la Tienda de Ropa. Selecciona un producto:\n\n"
    for p in productos:
        catalogo += f"{p['id']}. {p['nombre']} - ${p['precio']}\n"
    await update.message.reply_text(catalogo)

async def manejar_mensaje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    texto = update.message.text.strip()
    if chat_id not in usuarios:
        await update.message.reply_text("Escribi /start para comenzar.")
        return
    estado_actual = usuarios[chat_id]["estado"]
    # Máquina de estados: delega el mensaje según el estado actual del usuario
    if estado_actual == ESPERANDO_PRODUCTO:
        await manejar_producto(update, chat_id, texto)
    elif estado_actual == ESPERANDO_ENVIO:
        await manejar_envio(update, chat_id, texto)
    elif estado_actual == ESPERANDO_PAGO:
        await manejar_pago(update, chat_id, texto)

async def manejar_producto(update: Update, chat_id: int, texto: str):
    # Camino infeliz: entrada no numérica
    if not texto.isdigit():
        await update.message.reply_text("Por favor ingresa el número del producto.")
        return
    id_seleccionado = int(texto)
    producto = next((p for p in productos if p["id"] == id_seleccionado), None)
    # Camino infeliz: producto inexistente en el catálogo
    if producto is None:
        await update.message.reply_text("Producto no válido. Ingresa un número del catálogo.")
        return
    # Gateway: ¿Hay stock?
    if producto["stock"] == 0:
        await update.message.reply_text(
            f"{producto['nombre']} no tiene stock disponible. Elegí otro producto."
        )
        return
    # Hay stock, avanza el proceso
    usuarios[chat_id]["producto"] = producto
    usuarios[chat_id]["estado"] = ESPERANDO_ENVIO
    teclado = [[opcion] for opcion in metodos_envio]
    markup = ReplyKeyboardMarkup(teclado, one_time_keyboard=True)
    await update.message.reply_text("Selecciona el método de envío:", reply_markup=markup)

async def manejar_envio(update: Update, chat_id: int, texto: str):
    if texto not in metodos_envio:
        teclado = [[opcion] for opcion in metodos_envio]
        markup = ReplyKeyboardMarkup(teclado, one_time_keyboard=True)
        await update.message.reply_text(
            "Opción no válida. Selecciona un método de envío:",
            reply_markup=markup
        )
        return
    usuarios[chat_id]["envio"] = texto
    usuarios[chat_id]["estado"] = ESPERANDO_PAGO
    teclado = [[opcion] for opcion in metodos_pago]
    markup = ReplyKeyboardMarkup(teclado, one_time_keyboard=True)
    await update.message.reply_text("Selecciona el método de pago:", reply_markup=markup)

async def manejar_pago(update: Update, chat_id: int, texto: str):
    if texto not in metodos_pago:
        teclado = [[opcion] for opcion in metodos_pago]
        markup = ReplyKeyboardMarkup(teclado, one_time_keyboard=True)
        await update.message.reply_text(
            "Opción no válida. Selecciona un método de pago:",
            reply_markup=markup
        )
        return
    usuarios[chat_id]["pago"] = texto
    # Gateway: ¿Pago Aprobado?
    pago_aprobado = simular_pago(texto)
    if not pago_aprobado:
        teclado = [[opcion] for opcion in metodos_pago]
        markup = ReplyKeyboardMarkup(teclado, one_time_keyboard=True)
        await update.message.reply_text(
            "Pago rechazado. Selecciona otro método de pago:",
            reply_markup=markup
        )
        return
    # Pago aprobado, cierre del proceso
    usuarios[chat_id]["estado"] = PROCESO_FINALIZADO
    producto = usuarios[chat_id]["producto"]
    envio = usuarios[chat_id]["envio"]
    resumen = (
        f"Pedido confirmado.\n\n"
        f"Producto: {producto['nombre']}\n"
        f"Precio: ${producto['precio']}\n"
        f"Envio: {envio}\n"
        f"Pago: {texto}"
    )
    await update.message.reply_text(resumen)
import random
def simular_pago(metodo: str) -> bool:
    # Simula aprobación de pago con 80% de probabilidad de éxito
    return random.random() > 0.2

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar_mensaje))
    print("Bot corriendo...")
    app.run_polling()
if __name__ == "__main__":
    main()