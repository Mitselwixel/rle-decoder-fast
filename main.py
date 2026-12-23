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
- Everything runs inside a function, with the tables and the ``os``
  functions bound as default arguments, so the hot loop reads locals
  instead of module globals. That alone cut about a fifth off the
  whole-run time on the public practice/large lines locally.
"""

from os import environ, listdir, open, read, write


def main(
    environ=environ,
    listdir=listdir,
    open=open,
    read=read,
    write=write,
    # Translation table: digit bytes map to 0-9, every other byte itself.
    digits=bytes(range(48)) + bytes(range(10)) + bytes(range(58, 256)),
    # single[b] is the one-byte bytes object for byte value b.
    single=[bytes([i]) for i in range(256)],
):
    # The grader mounts /input and /output; its local process driver
    # hands the same directories over as environment variables instead.
    input_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        name = listdir(input_dir)[0]
    except Exception:
        name = None

    if name:
        # At most 100,000 pairs of a letter plus up to 7 digits, plus LF.
        data = read(open(input_dir + "/" + name, 0), 800001)
    else:
        data = read(0, 800001)

    if data and data[-1] == 10:  # strip the single trailing LF
        data = data[:-1]
    data = data.translate(digits)

    out = bytearray()
    letter = 0
    count = 0
    for b in data:
        if b > 96:  # a lowercase letter starts a new run
            if count:
                out += single[letter] * count
            letter = b
            count = 0
        else:  # a digit, already translated to its value 0-9
            count = count * 10 + b
    out += single[letter] * count
    out.append(10)

    if name:
        output_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        # 577 = O_WRONLY | O_CREAT | O_TRUNC on Linux.
        fd = open(output_dir + "/" + name[:-2] + "out", 577, 0o644)
    else:
        fd = 1
    view = memoryview(out)
    while view:
        view = view[write(fd, view):]


main()
