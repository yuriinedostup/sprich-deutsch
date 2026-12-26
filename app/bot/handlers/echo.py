from aiogram import F, Router
from aiogram.types import Message

router = Router(name="echo")


@router.message(F.text)
async def echo_handler(message: Message) -> None:
    """Echo the message back to the user."""
    await message.send_copy(chat_id=message.chat.id)
