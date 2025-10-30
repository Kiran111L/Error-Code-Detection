from flask import Flask, render_template, request, session, redirect, url_for
import numpy as np
import math
from functools import reduce

app = Flask(__name__)
app.secret_key = "supersecretkey"  # Needed for session storage

# ------------------ SHANNON–FANO ------------------
class Compress:
    def __init__(self, correspond):
        self.original = correspond
        self.count = 0
        self.code = ""
        self.probability = 0


class ShannonFanoCompression:
    def __getProbability(self, compressor):
        return compressor.probability

    def compress_data(self, data):
        processed = []
        compressor = []
        total_length = len(data)

        for ch in data:
            if ch not in processed:
                processed.append(ch)
                count = data.count(ch)
                prob = count / total_length
                comp = Compress(ch)
                comp.count = count
                comp.probability = prob
                compressor.append(comp)

        sorted_compressor = sorted(compressor, key=self.__getProbability, reverse=True)
        split = self.__splitter([i.probability for i in sorted_compressor], 0)
        self.__encoder(sorted_compressor, split)
        return sorted_compressor

    def __splitter(self, probability, pointer):
        diff = sum(probability[:pointer+1]) - sum(probability[pointer+1:])
        if diff < 0:
            point = self.__splitter(probability, pointer + 1)
            diff_1 = sum(probability[:point]) - sum(probability[point:])
            diff_2 = sum(probability[:point+1]) - sum(probability[point+1:])
            return point-1 if abs(diff_1) < abs(diff_2) else point
        return pointer

    def __encoder(self, compressor, split):
        if split >= 0:
            part_1 = compressor[:split + 1]
            for i in part_1:
                i.code += "0"
            if len(part_1) > 1:
                self.__encoder(part_1, self.__splitter([i.probability for i in part_1], 0))

            part_2 = compressor[split + 1:]
            for i in part_2:
                i.code += "1"
            if len(part_2) > 1:
                self.__encoder(part_2, self.__splitter([i.probability for i in part_2], 0))


# ------------------ HAMMING CODE ------------------
class HammingCode:
    def __init__(self, message):
        self.data = message

    def encode(self):
        self.code = self.data.copy()
        message_len = len(self.code)
        r = 1
        while (2**r < message_len + r + 1):
            r += 1
        self.code.insert(0, 0)
        for i in range(1, message_len + r + 1):
            if math.log(i, 2) == math.ceil(math.log(i, 2)):
                self.code.insert(i, 0)
        for i in range(r):
            x = 2**i
            for j in range(1, len(self.code)):
                if ((j >> i) & 1) == 1 and x != j:
                    self.code[x] ^= self.code[j]
        return self.code

    def introduce_manual_error(self, code, index):
        received = code.copy()
        if 0 <= index < len(received):
            received[index] ^= 1
            return received, index
        else:
            return code, -1

    def detect_and_correct(self, received):
        pos = reduce(lambda x, y: x ^ y, [i for i, bit in enumerate(received) if bit])
        corrected = received.copy()
        if pos != 0 and pos < len(corrected):
            corrected[pos] ^= 1
        return pos, corrected


# ------------------ ROUTES ------------------
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/compress", methods=["POST"])
def compress():
    text = request.form["text"]

    compressor = ShannonFanoCompression()
    compressed_data = compressor.compress_data(text)
    encode_map = {i.original: i.code for i in compressed_data}
    bitstream = "".join(encode_map[ch] for ch in text)
    bit_list = [int(b) for b in bitstream]

    hamming = HammingCode(bit_list)
    encoded = hamming.encode()

    # store in session
    session["text"] = text
    session["encoded"] = encoded

    return render_template(
        "index.html",
        text=text,
        codes=compressed_data,
        bitstream=bitstream,
        encoded=encoded,
        step="flip"
    )


@app.route("/flip", methods=["POST"])
def flip():
    flip_input = request.form.get("flip_index")
    text = session.get("text")
    encoded = session.get("encoded")

    if encoded is None or text is None:
        return redirect(url_for("index"))

    hamming = HammingCode(encoded)

    flipped_index = -1
    received = encoded
    if flip_input and flip_input.isdigit():
        flipped_index = int(flip_input)
        received, flipped_index = hamming.introduce_manual_error(encoded, flipped_index)

    error_index, corrected = hamming.detect_and_correct(received)

    error_info = {
        "flipped_index": flipped_index,
        "error_index": error_index,
        "received": received,
        "corrected": corrected,
    }

    return render_template(
        "index.html",
        text=text,
        encoded=encoded,
        error_info=error_info,
        step="done"
    )


if __name__ == "__main__":
    app.run(debug=True)
