"""Local cross-encoder reranking; no network access at inference time."""
from pathlib import Path
import threading
import numpy as np

class Reranker:
    def __init__(self,folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        folder=Path(folder)
        self.tokenizer=Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=512)
        pad_id=self.tokenizer.token_to_id('<pad>')
        self.tokenizer.enable_padding(pad_id=1 if pad_id is None else pad_id,pad_token='<pad>')
        options=ort.SessionOptions()
        options.intra_op_num_threads=4
        options.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(folder/'model_quantized.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
        self.names={x.name for x in self.session.get_inputs()}
        self.lock=threading.Lock()

    def rank(self,question,rows):
        scores=[]
        with self.lock:
            for start in range(0,len(rows),2):
                part=rows[start:start+2]
                encoded=self.tokenizer.encode_batch([(question,r['text']) for r in part])
                inputs={'input_ids':np.array([x.ids for x in encoded],dtype=np.int64),'attention_mask':np.array([x.attention_mask for x in encoded],dtype=np.int64),'token_type_ids':np.array([x.type_ids for x in encoded],dtype=np.int64)}
                logits=self.session.run(None,{k:v for k,v in inputs.items() if k in self.names})[0]
                scores.extend(np.asarray(logits).reshape(-1).tolist())
        if len(scores)!=len(rows):raise RuntimeError('Reranker result count mismatch')
        result=[]
        for position,(row,logit) in enumerate(zip(rows,scores)):
            # Keep a small contribution from the existing course-aware retrieval order.
            # Use raw relevance logits: sigmoid saturation would erase useful rank differences.
            blend=float(logit)+.15/(1+position/5)
            result.append({**row,'rerank_score':round(float(logit),4),'evidence_rank_score':round(float(blend),5)})
        return sorted(result,key=lambda x:x['evidence_rank_score'],reverse=True)
