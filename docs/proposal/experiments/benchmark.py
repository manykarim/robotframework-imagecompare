import sys, time, statistics, os, importlib, tempfile
which, path = sys.argv[1], os.path.abspath(sys.argv[2])
O = os.path.abspath(sys.argv[3])
sys.path.insert(0, path)
from robot.libraries.BuiltIn import BuiltIn
_v={"${LOG FILE}":"NONE","${OUTPUTDIR}":tempfile.gettempdir(),"${OUTPUT DIR}":tempfile.gettempdir()}
BuiltIn.get_variable_value = lambda self, name, default=None: _v.get(name, default)
os.chdir(tempfile.mkdtemp())
if which == "doctest":
    from DocTest.VisualTest import VisualTest as Lib
else:
    from ImageCompare import ImageCompare as Lib
lib = Lib()
T=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "atest", "testdata")
cases=[("450px photo, equal",f"{T}/Beach_left.jpg",f"{T}/Beach_left.jpg"),
       ("450px photo, different",f"{T}/Beach_left.jpg",f"{T}/Beach_right.jpg"),
       ("800x480 web, different",f"{O}/ref.png",f"{O}/v_r_digit.png"),
       ("A4@200dpi, equal",f"{O}/a4_ref.png",f"{O}/a4_ref.png"),
       ("A4@200dpi, different",f"{O}/a4_ref.png",f"{O}/a4_cand.png")]
import io, contextlib
for name,a,b in cases:
    ts=[]
    for i in range(6):
        t=time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()):
            try: lib.compare_images(a,b)
            except AssertionError: pass
        ts.append(time.perf_counter()-t)
    print(f"{which:9s} {name:24s} median {statistics.median(ts[1:])*1000:8.1f} ms")
