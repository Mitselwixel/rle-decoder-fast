"""Fastest run-length decoder.

Reads one run-length encoded line (letter/count pairs such as ``a3b2c1``)
from the single file in ``/input`` and writes the decoded string plus one
newline to the matching file in ``/output``. With no input file it falls
back to stdin/stdout.

Speed notes, from local benchmarks over the public practice/large lines
and synthetic profiles (mostly ones, one-digit, two-digit counts):

- No heavy imports: ``os`` is already loaded by the interpreter, and its
  raw ``read``/``write`` avoid buffered-IO object setup.
- One C-level ``bytes.translate`` turns digit bytes ``'0'``-``'9'`` into
  their values 0-9, so the parse loop needs no per-digit subtraction.
- A single loop over the bytes builds each count digit by digit and
  appends each run to a ``bytearray`` with one C-level repeat; this beat
  regex splitting, translate+split with ``int()`` per count, string
  loops, and list-of-runs joining on every profile tried.
- The answer is written in one ``write`` (looping only if the OS ever
  accepts a partial write), with no final copy of the output buffer.
"""

from os import listdir, open, read, write

# Translation table: digit bytes map to 0-9, every other byte is itself.
DIGITS = bytes(range(48)) + bytes(range(10)) + bytes(range(58, 256))
# SINGLE[b] is the one-byte bytes object for byte value b.
SINGLE = [bytes([i]) for i in range(256)]

try:
    name = listdir("/input")[0]
except Exception:
    name = None

if name:
    # At most 100,000 pairs of a letter plus up to 7 digits, plus the LF.
    data = read(open("/input/" + name, 0), 800001)
else:
    data = read(0, 800001)

if data and data[-1] == 10:  # strip the single trailing LF
    data = data[:-1]
data = data.translate(DIGITS)

out = bytearray()
letter = 0
count = 0
for b in data:
    if b > 96:  # a lowercase letter starts a new run
        if count:
            out += SINGLE[letter] * count
        letter = b
        count = 0
    else:  # a digit, already translated to its value 0-9
        count = count * 10 + b
out += SINGLE[letter] * count
out.append(10)

if name:
    # 577 = O_WRONLY | O_CREAT | O_TRUNC on Linux.
    fd = open("/output/" + name[:-2] + "out", 577, 0o644)
else:
    fd = 1
view = memoryview(out)
while view:
    view = view[write(fd, view):]
