import time
from os.path import split, splitext

from robot.api import logger

from .io import load_image


class CompareImage:
    """An image file loaded for comparison. Masks are applied by ``ImageCompare`` on copies."""

    def __init__(self, image, role="image"):
        tic = time.perf_counter()

        self.role = role
        self.image = str(image)
        self.path, self.filename = split(self.image)
        self.filename_without_extension, self.extension = splitext(self.filename)
        self.opencv_images = []
        self.load_image_into_array()

        toc = time.perf_counter()
        logger.debug(f"Compare Image Object created in {toc - tic:0.4f} seconds")

    def load_image_into_array(self):
        img = load_image(self.image, self.role)
        if self.opencv_images:
            self.opencv_images[0] = img
        else:
            self.opencv_images.append(img)
