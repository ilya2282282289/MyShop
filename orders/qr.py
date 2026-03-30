from io import BytesIO

from PIL import Image, ImageDraw


SIZE = 21
DATA_CODEWORDS = 19
ECC_CODEWORDS = 7
FORMAT_MASK_0 = 0b111011111000100


def qr_png_bytes(data: str, scale: int = 10, border: int = 4) -> bytes:
    matrix = _build_matrix(data.encode("utf-8"))
    image = _matrix_to_image(matrix, scale=scale, border=border)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _build_matrix(data: bytes) -> list[list[bool]]:
    if len(data) > 17:
        raise ValueError("Version 1-L QR payload is too long")

    data_codewords = _encode_data(data)
    ecc = _reed_solomon(data_codewords, ECC_CODEWORDS)
    all_codewords = data_codewords + ecc
    bits = []
    for codeword in all_codewords:
        for shift in range(7, -1, -1):
            bits.append((codeword >> shift) & 1)

    modules = [[False] * SIZE for _ in range(SIZE)]
    is_function = [[False] * SIZE for _ in range(SIZE)]

    _draw_function_patterns(modules, is_function)
    _draw_codewords(modules, is_function, bits)
    _apply_mask_0(modules, is_function)
    _draw_format_bits(modules, is_function)
    return modules


def _encode_data(data: bytes) -> list[int]:
    bits = [0, 1, 0, 0]
    length = len(data)
    for shift in range(7, -1, -1):
        bits.append((length >> shift) & 1)
    for byte in data:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)

    capacity = DATA_CODEWORDS * 8
    terminator = min(4, capacity - len(bits))
    bits.extend([0] * terminator)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_codewords = []
    for index in range(0, len(bits), 8):
        value = 0
        for bit in bits[index:index + 8]:
            value = (value << 1) | bit
        data_codewords.append(value)

    pads = [0xEC, 0x11]
    pad_index = 0
    while len(data_codewords) < DATA_CODEWORDS:
        data_codewords.append(pads[pad_index % 2])
        pad_index += 1
    return data_codewords


def _reed_solomon(data: list[int], degree: int) -> list[int]:
    generator = [1]
    for index in range(degree):
        generator = _poly_multiply(generator, [1, _gf_pow(2, index)])

    result = [0] * degree
    for byte in data:
        factor = byte ^ result[0]
        result = result[1:] + [0]
        for idx in range(degree):
            result[idx] ^= _gf_multiply(generator[idx + 1], factor)
    return result


def _poly_multiply(left: list[int], right: list[int]) -> list[int]:
    result = [0] * (len(left) + len(right) - 1)
    for i, left_value in enumerate(left):
        for j, right_value in enumerate(right):
            result[i + j] ^= _gf_multiply(left_value, right_value)
    return result


def _gf_multiply(x: int, y: int) -> int:
    result = 0
    while y:
        if y & 1:
            result ^= x
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
        y >>= 1
    return result


def _gf_pow(x: int, power: int) -> int:
    result = 1
    for _ in range(power):
        result = _gf_multiply(result, x)
    return result


def _draw_function_patterns(modules: list[list[bool]], is_function: list[list[bool]]) -> None:
    for row, col in ((0, 0), (0, SIZE - 7), (SIZE - 7, 0)):
        _draw_finder(modules, is_function, row, col)

    for idx in range(SIZE):
        if not is_function[6][idx]:
            modules[6][idx] = idx % 2 == 0
            is_function[6][idx] = True
        if not is_function[idx][6]:
            modules[idx][6] = idx % 2 == 0
            is_function[idx][6] = True

    modules[SIZE - 8][8] = True
    is_function[SIZE - 8][8] = True

    format_positions = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        (8, SIZE - 1), (8, SIZE - 2), (8, SIZE - 3), (8, SIZE - 4),
        (8, SIZE - 5), (8, SIZE - 6), (8, SIZE - 7),
        (SIZE - 8, 8), (SIZE - 7, 8), (SIZE - 6, 8), (SIZE - 5, 8),
        (SIZE - 4, 8), (SIZE - 3, 8), (SIZE - 2, 8), (SIZE - 1, 8),
    ]
    for row, col in format_positions:
        is_function[row][col] = True


def _draw_finder(modules: list[list[bool]], is_function: list[list[bool]], top: int, left: int) -> None:
    for row in range(-1, 8):
        for col in range(-1, 8):
            r = top + row
            c = left + col
            if 0 <= r < SIZE and 0 <= c < SIZE:
                in_border = row in (-1, 7) or col in (-1, 7)
                in_ring = row in (0, 6) or col in (0, 6)
                in_center = 2 <= row <= 4 and 2 <= col <= 4
                modules[r][c] = in_ring or in_center
                if in_border:
                    modules[r][c] = False
                is_function[r][c] = True


def _draw_codewords(modules: list[list[bool]], is_function: list[list[bool]], bits: list[int]) -> None:
    bit_index = 0
    row = SIZE - 1
    direction = -1
    for right in range(SIZE - 1, 0, -2):
        if right == 6:
            right -= 1
        while True:
            for col in (right, right - 1):
                if not is_function[row][col] and bit_index < len(bits):
                    modules[row][col] = bits[bit_index] == 1
                    bit_index += 1
            row += direction
            if row < 0 or row >= SIZE:
                row -= direction
                direction = -direction
                break


def _apply_mask_0(modules: list[list[bool]], is_function: list[list[bool]]) -> None:
    for row in range(SIZE):
        for col in range(SIZE):
            if not is_function[row][col] and (row + col) % 2 == 0:
                modules[row][col] = not modules[row][col]


def _draw_format_bits(modules: list[list[bool]], is_function: list[list[bool]]) -> None:
    del is_function
    bits = [(FORMAT_MASK_0 >> shift) & 1 for shift in range(14, -1, -1)]
    first = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    ]
    second = [
        (SIZE - 1, 8), (SIZE - 2, 8), (SIZE - 3, 8), (SIZE - 4, 8),
        (SIZE - 5, 8), (SIZE - 6, 8), (SIZE - 7, 8),
        (8, SIZE - 8), (8, SIZE - 7), (8, SIZE - 6), (8, SIZE - 5),
        (8, SIZE - 4), (8, SIZE - 3), (8, SIZE - 2), (8, SIZE - 1),
    ]
    for (row, col), bit in zip(first, bits):
        modules[row][col] = bit == 1
    for (row, col), bit in zip(second, bits):
        modules[row][col] = bit == 1


def _matrix_to_image(matrix: list[list[bool]], scale: int, border: int) -> Image.Image:
    image_size = (SIZE + border * 2) * scale
    image = Image.new("RGB", (image_size, image_size), "white")
    draw = ImageDraw.Draw(image)
    for row, values in enumerate(matrix):
        for col, value in enumerate(values):
            if value:
                left = (col + border) * scale
                top = (row + border) * scale
                draw.rectangle(
                    [left, top, left + scale - 1, top + scale - 1],
                    fill="black",
                )
    return image
