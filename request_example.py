import requests
import time

# Загружаем изображение на апскейл
with open("upscale/photo_in/lama_300px.png", 'rb') as img:
    response = requests.post("http://127.0.0.1:5000/upscale",
                             files={'image': img})
    print(response.status_code)
    print(response.json())
    task_id = response.json()['task_id']

status = "PENDING"
result_url = None

# Ожидаем завершения задачи
while status not in {"SUCCESS", "FAILURE"}:
    time.sleep(1)
    response = requests.get(f"http://127.0.0.1:5000/tasks/{task_id}")
    data = response.json()
    status = data["status"]

    if status == "SUCCESS":
        result_url = data.get("result_url")

    print(f"Status: {status}")

print(f'{status=}')
print(f'{result_url=}')

# Если задача выполнена успешно — скачиваем результат
if result_url:
    filename = result_url.split('/')[-1]
    download_response = requests.get(f"http://127.0.0.1:5000{result_url}")

    if download_response.status_code == 200:
        with open(f"upscale/photo_out/{filename}", 'wb') as out_file:
            out_file.write(download_response.content)
        print(f"Файл сохранён: upscale/photo_out/{filename}")
    else:
        print("Ошибка при скачивании файла")
