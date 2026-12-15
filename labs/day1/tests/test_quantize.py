"""Day 1 Step 11: quantization. Offline: a tiny stand-in ONNX model replaces MiniLM, so no model files are needed.
The exercise test FAILS until Exercise 3 is done."""
import pytest

from labs.day1 import quantize as q

np = pytest.importorskip("numpy")
onnx = pytest.importorskip("onnx")
VOCAB = [f"w{i}" for i in range(400)] + ["[PAD]", "[UNK]"]


def tiny_model() -> bytes:
    """input_ids -> embedding lookup -> two dense layers -> one vector per token (like a small encoder)."""
    from onnx import TensorProto, helper, numpy_helper
    rng = np.random.default_rng(7)
    emb = numpy_helper.from_array(rng.normal(size=(len(VOCAB), 128)).astype(np.float32), "emb")
    w1 = numpy_helper.from_array(rng.normal(scale=0.1, size=(128, 128)).astype(np.float32), "w1")
    w2 = numpy_helper.from_array(rng.normal(scale=0.1, size=(128, 128)).astype(np.float32), "w2")
    nodes = [helper.make_node("Gather", ["emb", "input_ids"], ["x0"]),
             helper.make_node("MatMul", ["x0", "w1"], ["x1"]),
             helper.make_node("Relu", ["x1"], ["x2"]),
             helper.make_node("MatMul", ["x2", "w2"], ["hidden"])]
    graph = helper.make_graph(
        nodes, "tiny",
        [helper.make_tensor_value_info("input_ids", TensorProto.INT64, ["b", "s"]),
         helper.make_tensor_value_info("attention_mask", TensorProto.INT64, ["b", "s"])],
        [helper.make_tensor_value_info("hidden", TensorProto.FLOAT, ["b", "s", 128])], [emb, w1, w2])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 8
    return model.SerializeToString()


def tokenizer():
    from tokenizers import Tokenizer, models, pre_tokenizers
    tok = Tokenizer(models.WordLevel({w: i for i, w in enumerate(VOCAB)}, unk_token="[UNK]"))
    tok.pre_tokenizer = pre_tokenizers.Whitespace()
    tok.enable_padding(pad_id=VOCAB.index("[PAD]"), pad_token="[PAD]")
    return tok


def test_int8_copy_is_smaller_and_close(tmp_path):
    from labs.day2.embedder import LocalEmbedder
    raw = tiny_model()
    out = q.quantize(raw, tmp_path / "int8.onnx")
    assert out.stat().st_size < 0.5 * len(raw)                 # 1 byte a weight against 4
    tok = tokenizer()
    fp32 = LocalEmbedder(session=q._session(raw), tokenizer=tok)
    int8 = LocalEmbedder(session=q._session(str(out)), tokenizer=tok)
    passages = [" ".join(f"w{(i * 7 + j) % 400}" for j in range(12)) for i in range(20)]
    m = q.compare(fp32, int8, passages, [f"d{i}" for i in range(20)], passages[:5], k=3)
    assert m["mean_cosine"] > 0.98
    assert m["fp32_ms_per_passage"] > 0 and m["int8_ms_per_passage"] > 0


@pytest.mark.exercise
def test_topk_agreement():
    assert q.topk_agreement(["a", "b", "c"], ["b", "a", "d"], 3) == pytest.approx(2 / 3)
    assert q.topk_agreement(["a", "b", "c", "x"], ["c", "b", "a", "y"], 3) == 1.0
    assert q.topk_agreement(["a", "b"], ["c", "d"], 2) == 0.0
    assert q.topk_agreement(["a"], ["a", "b", "c"], 5) == 1.0          # shorter list sets the divisor
    assert q.topk_agreement([], [], 5) == 1.0
