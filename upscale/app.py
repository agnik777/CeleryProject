# upscale.app.py
import uuid
import os
from flask import Flask, request, jsonify, send_from_directory
from flask.views import MethodView
import celery
from celery import Celery
from celery.result import AsyncResult
from upscale import upscale


app_name = 'app'
app = Flask(app_name)
app.config['UPLOAD_FOLDER'] = 'photo_in'
app.config['PROCESSED_FOLDER'] = 'photo_out'

# Создаём директории, если их нет
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

celery_app = Celery(
    app_name,
    backend='redis://localhost:6379/1',
    broker='redis://localhost:6379/2'
)

celery_app.conf.update(app.config)


class ContextTask(celery.Task):
    def __call__(self, *args, **kwargs):
        with app.app_context():
            return self.run(*args, **kwargs)


celery.Task = ContextTask

@celery_app.task()
def process_upscale(input_path):
    filename = os.path.basename(input_path)
    name, ext = os.path.splitext(filename)
    output_filename = f"{name}_upscaled{ext}"
    output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
    upscale(input_path, output_path)
    return output_filename


class UpscaleAPI(MethodView):
    def post(self):
        if 'image' not in request.files:
            return jsonify({'error': 'No image provided'}), 400
        image = request.files['image']
        if not image.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            return jsonify({'error': 'Invalid file format'}), 400
        extension = image.filename.rsplit('.', 1)[-1]
        filename = f"{uuid.uuid4()}.{extension}"
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(path)
        task = process_upscale.delay(path)
        return jsonify({'task_id': task.id})


class TaskStatusAPI(MethodView):
    def get(self, task_id):
        task = AsyncResult(task_id, app=celery_app)
        if task.state == 'SUCCESS':
            result_url = f"/processed/{task.result}"
            return jsonify({
                'status': task.state,
                'result_url': result_url
            })
        return jsonify({'status': task.state})


# Регистрация роутов
app.add_url_rule('/upscale',
                 view_func=UpscaleAPI.as_view('upscale_api'),
                 methods=['POST'])
app.add_url_rule('/tasks/<task_id>',
                 view_func=TaskStatusAPI.as_view('task_status_api'),
                 methods=['GET'])
app.add_url_rule('/processed/<path:filename>',
                 view_func=lambda filename: send_from_directory(
                     app.config['PROCESSED_FOLDER'], filename))


if __name__ == '__main__':
    app.run()
