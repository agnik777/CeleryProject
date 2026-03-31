# upscale.upscale.py
import cv2
from cv2 import dnn_superres


# Глобальная переменная для хранения модели
_scaler = None

def _load_model(model_path: str = 'EDSR_x2.pb'):
    global _scaler
    if _scaler is None:
        _scaler = dnn_superres.DnnSuperResImpl_create()
        _scaler.readModel(model_path)
        _scaler.setModel("edsr", 2)


def upscale(input_path: str, output_path: str,
            model_path: str = 'EDSR_x2.pb') -> None:
    """
    Апскейлит изображение, загружая модель только один раз.
    """
    global _scaler
    if _scaler is None:
        _load_model(model_path)

    image = cv2.imread(input_path)
    if image is None:
        raise ValueError(f"Failed to read image: {input_path}")
    result = _scaler.upsample(image)
    cv2.imwrite(output_path, result)


def example():
    upscale('photo_in/lama_300px.png',
            'photo_out/lama_600px.png')

if __name__ == '__main__':
    example()
