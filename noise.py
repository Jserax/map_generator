import random
from typing import Optional

import numpy as np
import opensimplex


def interpolant(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def generate_perlin_noise_2d(shape, res, tileable=(False, False), interpolant=interpolant):
    delta = (res[0] / shape[0], res[1] / shape[1])
    d = (shape[0] // res[0], shape[1] // res[1])
    grid = np.mgrid[0 : res[0] : delta[0], 0 : res[1] : delta[1]].transpose(1, 2, 0) % 1
    # Gradients
    angles = 2 * np.pi * np.random.rand(res[0] + 1, res[1] + 1)
    gradients = np.dstack((np.cos(angles), np.sin(angles)))
    if tileable[0]:
        gradients[-1, :] = gradients[0, :]
    if tileable[1]:
        gradients[:, -1] = gradients[:, 0]
    gradients = gradients.repeat(d[0], 0).repeat(d[1], 1)
    g00 = gradients[: -d[0], : -d[1]]
    g10 = gradients[d[0] :, : -d[1]]
    g01 = gradients[: -d[0], d[1] :]
    g11 = gradients[d[0] :, d[1] :]
    # Ramps
    n00 = np.sum(np.dstack((grid[:, :, 0], grid[:, :, 1])) * g00, 2)
    n10 = np.sum(np.dstack((grid[:, :, 0] - 1, grid[:, :, 1])) * g10, 2)
    n01 = np.sum(np.dstack((grid[:, :, 0], grid[:, :, 1] - 1)) * g01, 2)
    n11 = np.sum(np.dstack((grid[:, :, 0] - 1, grid[:, :, 1] - 1)) * g11, 2)
    # Interpolation
    t = interpolant(grid)
    n0 = n00 * (1 - t[:, :, 0]) + t[:, :, 0] * n10
    n1 = n01 * (1 - t[:, :, 0]) + t[:, :, 0] * n11
    return np.sqrt(2) * ((1 - t[:, :, 1]) * n0 + t[:, :, 1] * n1)


def generate_fractal_noise_2d(
    shape,
    res,
    octaves=1,
    persistence=0.5,
    lacunarity=2,
    tileable=(False, False),
    interpolant=interpolant,
):
    noise = np.zeros(shape)
    frequency = 1
    amplitude = 1
    for _ in range(octaves):
        noise += amplitude * generate_perlin_noise_2d(
            shape, (frequency * res[0], frequency * res[1]), tileable, interpolant
        )
        frequency *= lacunarity
        amplitude *= persistence
    return noise


class FractalOpenSimplex:
    def __init__(
        self,
        seed: Optional[int] = None,
        octaves: int = 4,
        persistence: float = 0.5,
        lacunarity: float = 2.0,
    ):
        """
        Генератор фрактального шума OpenSimplex

        Параметры:
        - seed: начальное значение для генератора (None для случайного)
        - octaves: количество октав шума
        - persistence: множитель амплитуды для каждой октавы (0-1)
        - lacunarity: множитель частоты для каждой октавы (>1)
        """
        self.seed = seed if seed is not None else random.randint(0, 2**32)
        self.octaves = octaves
        self.persistence = persistence
        self.lacunarity = lacunarity
        self.generator = opensimplex.OpenSimplex(seed=self.seed)

    def generate_2d_noise(
        self,
        width: int,
        height: int,
        scale: float = 1.0,
        x_offset: float = 0.0,
        y_offset: float = 0.0,
    ) -> np.ndarray:
        """
        Генерация 2D массива фрактального шума

        Параметры:
        - width, height: размеры выходного массива
        - scale: масштаб шума (меньше = более плавный шум)
        - x_offset, y_offset: смещение координат шума
        """
        # Создаем координатную сетку

        # Инициализация массива для результата
        noise_map = np.zeros((height, width))
        # Параметры фрактального шума
        amplitude = 1.0
        frequency = 1.0
        max_value = 0.0  # Для нормализации
        for _ in range(self.octaves):
            x_offset += 1
            y_offset += 1
            # Генерируем шум для текущей октавы
            x = np.linspace(x_offset, x_offset + scale, width)
            y = np.linspace(y_offset, y_offset + scale, height)
            noise_map += self.generator.noise2array(x * frequency, y * frequency) * amplitude

            max_value += amplitude
            amplitude *= self.persistence
            frequency *= self.lacunarity

        # Нормализация результата
        return noise_map / max_value

    # Создаем генератор шума


noise_gen = FractalOpenSimplex(seed=45, octaves=6, persistence=0.5, lacunarity=2.0)

# Генерируем 2D массив шума 256x256
noise_map = noise_gen.generate_2d_noise(256, 256, 4.0)
