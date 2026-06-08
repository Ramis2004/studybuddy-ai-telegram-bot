import asyncio
import base64
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import BufferedInputFile
from openai import AsyncOpenAI
from dotenv import load_dotenv

#we load .env file
load_dotenv()

TG_KEY = os.getenv("TG_KEY")
AI_KEY = os.getenv("AI_KEY")

bot = Bot(token=TG_KEY)
dp = Dispatcher()
client = AsyncOpenAI(api_key=AI_KEY)

#memory
user_memory = {}

System_prompt = (
                    "You are a helpful Telegram assistant. "
                    "Reply in the same language as the user. "
                    "Keep answers short and clear."
                )
# start
@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "Hello!\n"
        "I am an AI bot 🤖\n\n"
        "💬 Ask anything\n"
        "🎨 Or write 'draw ...','create ...' or 'generate ...'to generate an image"
        "/clear - reset memory"
    )
#reset memnory
@dp.message(F.text == "/reset")
async def clear(message: types.Message):
    user_id = message.from_user.id
    user_memory[user_id] = [
        {"role": "system", "content": System_prompt}
    ]
    await message.answer("Memory reseted")

#Оснавной обработчик
@dp.message()
async def chat(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text

    if not user_text:
        return

    #create a  memory
    if user_id not in user_memory:user_memory[user_id] = [
        {"role": "system", "content": System_prompt}
    ]

    #если нарисовать картинку
    if any(word in user_text.lower() for word in ["draw", "image", "нарисуй"]):
        await bot.send_chat_action(message.chat.id, "upload_photo")

        try:
            prompt = f"High quality image, 3D render, ultra realistic, detailed lighting, cinematic, 4k, octane render, blender style: {user_text}"

            result = await client.images.generate(
                model="gpt-image-1",
                prompt=prompt,
                size="1024x1024"
            )

            image_bytes = base64.b64decode(result.data[0].b64_json)
            photo = BufferedInputFile(image_bytes, filename="image.png")

            await message.answer_photo(photo)

        except Exception as e:
            import traceback
            traceback.print_exc()
            await message.answer(f"Image error:\n{e}")

    #usual text and memoty
    else:
        user_memory[user_id].append({
            "role": "user", "content": user_text
        })

        #limiting of memory after 12 messages and system
        user_memory[user_id] = ([user_memory[user_id][0]] + user_memory[user_id][-12:]
        )
    
        await bot.send_chat_action(message.chat.id, "typing")

        try:
            response = await client.responses.create(
                model="gpt-4.1",
                input=user_memory[user_id],
                max_output_tokens=200
            )

            answer=response.output_text

            #save answers
            user_memory[user_id].append({"role": "assistant", "content": answer
            })
            await message.answer(answer)

        except Exception as e:
            import traceback
            traceback.print_exc()
            await message.answer(f"OpenAI error:\n{e}")

#Старт
async def main():
    print("Bot started")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())