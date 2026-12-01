# Subpixel and resize reconstruction operators (A013)

**Status:** research specification and tiny CPU operator checks; pending independent acceptance. No RePixel model, trained checkpoint, reconstruction quality result, or hardware latency result is supplied. Base: `7520992a8c0013b784e520da1999799081cc0f11`. Retrieved sources: 2026-12-01. The consumed concise Wave 1 handoff SHA256 is `6b1d127965d129f906862eb4d0fa588c8487106b06ee826ad3fb4a75e6fcfc23`; the A010 transition review is approved and binds this task's context.

## 1. Contract and indexing

Proposed experiment convention: real-valued NCHW tensors, float32 CPU evaluation; batch N >= 1, feature channels F >= 1, output channels C (normally RGB C=3), positive integer H,W, scale r in {2,4}. Pixel centers have integer indices; top-left origin, y downward and x rightward. The output dimensions are exactly rH by rW, including odd H,W. No implicit crop/pad to a preferred size is permitted. A requested size that is not an exact integer multiple requires a separately specified resampler. Colors are independent numeric channels here; A019 must reconcile the working color/exposure domain with A011/A017 before training.

[PyTorch PixelShuffle, R1](https://docs.pytorch.org/docs/2.15/generated/torch.nn.PixelShuffle.html) documents the shape transformation. The explicit zero-based mapping below is this specification's derivation and is checked against the installed operator:

\[
Z\in\mathbb R^{N\times Cr^2\times H\times W},\qquad
Y[n,c,ry+a,rx+b]=Z[n,cr^2+ar+b,y,x],
\quad 0\le a,b<r.
\]

Equivalently, for HR indices u,v: a=u mod r, b=v mod r, y=floor(u/r), x=floor(v/r). The phase is `a*r+b`; the output color is outside the phase group. A different depth-to-space ordering must be explicitly permuted, never assumed compatible because its shapes match. Pixel shuffle changes placement only: no parameters, arithmetic interpolation, normalization, antialiasing, border access, or missing-detail recovery. An implementation can still incur allocation and data movement.

A preceding odd-kernel convolution uses stride 1, dilation 1 and p=(k-1)/2 explicit replication padding to retain H,W. It maps `N,F,H,W` to `N,C*r*r,H,W`; shuffle produces `N,C,rH,rW`. All output phase channels have separate weights unless a specified initialization or constraint ties them.

| Scale | RGB head shape before shuffle | Output shape | Phase channels for output c |
| --- | --- | --- | --- |
| 2x | N,12,H,W | N,3,2H,2W | 4c + {0,1,2,3}; rows {0,1}, {2,3} |
| 4x | N,48,H,W | N,3,4H,4W | 16c + {0,...,15}; row a contains 4a+{0,1,2,3} |

For N=1,C=1,H=1,W=2,r=2, let `Z[0,q,0,x]=10q+x`. The two output rows are `[0,10,1,11]` and `[20,30,21,31]`. For r=4 and H=W=1, channel values q=0,...,15 become the four rows `[0,1,2,3]`, `[4,5,6,7]`, `[8,9,10,11]`, `[12,13,14,15]`. A one at `Z[0,11,1,2]` with C=3,r=2 lands at `Y[0,2,3,5]`. A one at `Z[0,27,1,2]` with C=3,r=4 lands at `Y[0,1,6,11]`.

A two-stage 4x alternative is `N,F,H,W -> conv(F,4F) -> shuffle2 -> N,F,2H,2W -> conv(F,4C) -> shuffle2 -> N,C,4H,4W`. There is no nonlinearity in this operator-only control; an added activation is a separate architectural change. Its head has `4(F+C)(Fk²+1)` parameters with biases and `HW[4F²k²+16FCk²]` MACs per image. This is not generally equivalent to a direct 4x head: the second convolution sees a different grid and combines intermediate features.

## 2. Alternatives and alignment

[Shi et al., R2](https://arxiv.org/abs/1609.05158v2) proposes learning features in low resolution and converting them at the final subpixel layer. Its published speed and accuracy results belong to its original models, data, and devices; none are reproduced here.

Compare the following named baselines under one shared feature input and one separate end-to-end protocol:

| ID | Operator | Purpose and limitation |
| --- | --- | --- |
| B0-N / B0-L / B0-C | RGB nearest-exact / bilinear / bicubic resize | Untrained references; bicubic can overshoot; no learned reconstruction |
| H-SP | Conv(F,Cr²,k) then shuffle(r) | Independent phase filters; test independent versus repeated-phase initialization |
| H-RN | Nearest-exact resize features, then Conv(F,C,k) | Shared HR filter, potentially large HR feature allocation |
| H-RL | Bilinear resize features, then Conv(F,C,k) | Different interpolation response; smoothing is not automatically better quality |
| H-CN | Conv(F,C,k) then nearest-exact resize | Initialization equivalence control for repeated-phase H-SP; less phase freedom |
| H-SP22 | Two 2x heads as defined above | 4x architectural ablation; different parameter/operation budget |
| H-TC | Transposed convolution k=3,stride=2,padding=1,output_padding=1 | Diagnostic uneven-overlap control, not a proposed default |

For interpolation specify `size=(rH,rW)`, bilinear/bicubic `align_corners=False, antialias=False`; omit `align_corners` for nearest-exact. The half-pixel sampling coordinate in input-center units is `s(j)=(j+0.5)/r-0.5`. Clamp support to the nearest edge for out-of-range positions. Thus at 2x the first two coordinates are -0.25,0.25; at 4x they are -0.375,-0.125. At the far edge the last two coordinates are W-1.25,W-0.75 for 2x, before clamping source support. For 4x the last four are W-1.375,W-1.125,W-0.875,W-0.625. The final coordinate is W-0.5-0.5/r; these are clamped as needed. A one-pixel input stays constant. For nearest integer expansion, the selected source is floor(j/r); nearest and nearest-exact agree for this exact integer expansion, but their general resampling rules differ. These choices follow the documented geometry and mode distinctions in [PyTorch interpolate, R3](https://docs.pytorch.org/docs/2.15/generated/torch.nn.functional.interpolate.html).

Convolution padding is a separate choice from interpolation edge extension. Use replication padding before the kxk convolution and `padding=0` in the convolution. For positive H,W this permits 1x1 inputs; a reflection policy would need small-dimension exceptions. A zero-padded 3x3 normalized box on a constant-one image yields 4/9 at a corner, 6/9 along an edge, and 1 in its interior. Replication padding yields 1 everywhere. Always report border errors separately, never silently hide them with a benchmark crop.

HR target center u maps to LR coordinate `(u+0.5)/r-0.5` even when the network predicts it through a phase channel. Pixel shuffle itself neither enforces nor corrects that training alignment. A shifted degradation/target pairing can produce a geometrically wrong but shape-correct model.

## 3. Phase-consistent initialization and artifact risks

For output color c and phase (a,b), write the LR filter as W[c,a,b,i,dy,dx] and bias beta[c,a,b]. On a spatially constant feature vector v, away from any incompatible boundary treatment,

\[
Y_{c,a,b}=\sum_i v_i\sum_{dy,dx}W_{c,a,b,i,dy,dx}+\beta_{c,a,b}.
\]

Equal phase DC gains for every input channel and equal biases are sufficient for a constant field to lack phase modulation. This condition alone does not make the filters identical; edge/impulse fixtures are necessary. Independently randomized phase filters generally differ in these sums. Shuffle reveals those differences; it is not an averaging operation.

[Aitken et al., R4, section 2](https://arxiv.org/pdf/1707.02937) proposes initialization to convolution nearest-neighbor resize (ICNR). Instantiate one base filter K of shape C,F,k,k and replicate each output-color filter over its r² consecutive phase channels: `W[c*r*r+a*r+b]=K[c]`. Likewise set every phase bias for c to the same b[c], conventionally zero. Then, for all inputs and the same convolution padding,

\[
\operatorname{shuffle}_r(W*X+\beta)
=\operatorname{nearest}_r(K*X+b)
\]

at initialization, including boundaries. This identity is **convolution then resize**, not resize then convolution. Replication of filters in the wrong output-channel order or independent phase biases breaks it. No 1/r² scaling is needed: shuffle does not sum phases. A base zero-mean normal initialization with variance `1/(F*k²)` is a declared linear-head experiment choice; copying occurs after drawing the base tensor. For a ReLU feature layer the variance and nonlinearity are separate experimental choices. ICNR makes the phases initially equal; subsequent training can separate them and reintroduce artifacts. It does not guarantee accurate detail or eliminate block structure inherent in nearest expansion.

For a residual RGB model `Y=bilinear_r(input)+head(features)`, setting all final head weights and biases to zero instead reproduces the bilinear baseline exactly. This is an alternative initialization, not a simultaneous nonzero ICNR claim. At the first backward pass a zero final weight blocks feature-trunk gradients through that branch; final-head gradients can still update it. The comparison must state whether it uses direct output or this residual formulation.

[Odena, Dumoulin and Olah, R5](https://distill.pub/2016/deconv-checkerboard/) identifies uneven transposed-convolution overlap and learned-filter/gradient mechanisms. Kernel divisibility by stride prevents that particular uneven-coverage mechanism; it does not prove artifact-free learned output. For the diagnostic H-TC, [R6](https://docs.pytorch.org/docs/2.15/generated/torch.nn.ConvTranspose2d.html) gives `Hout=(H-1)s-2p+d(k-1)+output_padding+1`, hence 2H for k=3,s=2,p=1,d=1,output_padding=1. A constant-one input and all-one weights give interior coverage values 1,2,4 in two dimensions. Output padding resolves shape ambiguity; it is not an inserted smoothing border. Resize-convolution shares filters across HR locations, yet bad boundaries, biased training, loss sampling, ringing, or ordinary aliasing can still produce artifacts.

## 4. Fixtures and diagnostic measurements

Define a phase diagnostic on a constant-input output: `D=max_c(max_ab mean(Y[c,a::r,b::r])-min_ab mean(Y[c,a::r,b::r]))`. Compare the same number of samples per phase. Also compute per-phase standard deviation and global maximum absolute error to the known constant target. On arbitrary textured images, phase-mean differences may be genuine content; use a known target residual, not D alone. Initializations need not preserve the numeric constant itself unless the kernel's DC gain is constrained.

| Fixture | Expected observation | What it catches |
| --- | --- | --- |
| All channel/spatial indices; every one-hot, r=2,4, C=2,H=2,W=3 | Exact mapping and one output nonzero; unshuffle recovers input | Swapped phases, channels, axes, or lost values |
| Positive constant with phase gains q=0,...,r²-1 | D=r²-1 exactly | Deliberately visible checkerboard; confirms diagnostic sensitivity |
| Repeated base filters and repeated nonzero bias | Exact equality to conv-then-nearest for arbitrary input | Bias and filter phase consistency including borders |
| Same filters, bias only phase 1 increased by 0.1 | Corresponding HR phase changes by 0.1 | Bias-only checkerboard |
| Constant RGB; 1x1, odd 3x5 and even 2x4 inputs | Resizes preserve values within tolerance | Small shapes, exact dimensions, border alignment |
| Vertical step [0,0,1,1] | 2x bilinear [0,0,0,.25,.75,1,1,1]; 4x begins six zeros then .125,.375,.625,.875 then six ones | Half-pixel convention and edge response |
| Center and corner impulses | Record support, symmetry about declared centers and border mass; compare with explicit reference | Ringing, halo truncation, reflection/replication mismatch |
| Native checkerboard (-1)^(x+y), horizontal/vertical stripes, and ramps | Store target residuals by phase, not an assumption of a uniform result | Alias sensitivity and content-induced false positives |
| Zero-pad versus replicate 3x3 box; transposed-conv ones | Exact 4/9,6/9,1 boundary contrast; interior coverage 1,2,4 | Boundary attenuation and uneven overlap |

The executable fixture below covers the index/one-hot, phase, constants, step, padding and overlap cases. Impulse-response spectra, stripes/ramps, trained responses and perceptual comparisons remain proposed protocol work. No source implementation is added.

### Executable tiny CPU verification

Run from the repository root with the existing environment; the snippet performs no installs, downloads, GPU work or training. Extract the sole Python block and execute it, for example with the command recorded in the report. Tolerances are absolute 1e-6 for float32 interpolation, exact for integer permutation and repeated-filter equality where observed.

```python
import json
import torch
import torch.nn.functional as F

torch.set_num_threads(1)
torch.manual_seed(13)
torch.use_deterministic_algorithms(True)
results = {"torch": torch.__version__, "device": "cpu", "threads": 1,
           "index_values": 0, "one_hot_cases": 0, "scales": {}}
for r in (2, 4):
    for width in (1, 3, 8):
        last = ((r*width-1)+0.5)/r-0.5
        assert last == width-0.5-0.5/r
        expected_tail = ([width-1.25,width-0.75] if r==2 else
                         [width-1.375,width-1.125,width-0.875,width-0.625])
        assert [((j+0.5)/r-0.5) for j in range(r*width-r,r*width)] == expected_tail
    z = torch.arange(2*r*r*2*3).reshape(1, 2*r*r, 2, 3)
    out = F.pixel_shuffle(z, r)
    ref = torch.empty((1, 2, 2*r, 3*r), dtype=z.dtype)
    for c in range(2):
        for y in range(2):
            for x in range(3):
                for a in range(r):
                    for b in range(r):
                        q = c*r*r+a*r+b
                        ref[0,c,r*y+a,r*x+b] = z[0,q,y,x]
                        hot = torch.zeros_like(z)
                        hot[0,q,y,x] = 1
                        shuffled = F.pixel_shuffle(hot, r)
                        assert shuffled.sum().item() == 1
                        assert shuffled[0,c,r*y+a,r*x+b].item() == 1
                        results["one_hot_cases"] += 1
    assert torch.equal(out, ref)
    assert torch.equal(F.pixel_unshuffle(out, r), z)
    results["index_values"] += z.numel()
    x = torch.randn(1, 2, 3, 5)
    k = torch.randn(3, 2, 3, 3)
    bias = torch.tensor([0.2, -0.4, 0.7])
    base = F.conv2d(F.pad(x, (1,1,1,1), mode="replicate"), k, bias)
    w = k.repeat_interleave(r*r, dim=0)
    beta = bias.repeat_interleave(r*r)
    logits = F.conv2d(F.pad(x, (1,1,1,1), mode="replicate"), w, beta)
    icnr = F.pixel_shuffle(logits, r)
    nearest = F.interpolate(base, size=(3*r,5*r), mode="nearest-exact")
    assert torch.equal(icnr, nearest)
    bad = beta.clone()
    bad[1] += 0.1
    biased = F.pixel_shuffle(F.conv2d(F.pad(x,(1,1,1,1),mode="replicate"),w,bad),r)
    torch.testing.assert_close((biased-icnr)[0,0,0::r,1::r],
                              torch.full((3,5),0.1), atol=2e-6, rtol=0)
    phase = F.pixel_shuffle(torch.arange(r*r,dtype=torch.float32)
                            .reshape(1,r*r,1,1).expand(1,r*r,3,5),r)
    means = [phase[0,0,a::r,b::r].mean().item() for a in range(r) for b in range(r)]
    assert max(means)-min(means) == r*r-1
    for h, width in ((1,1),(3,5),(2,4)):
        constant = torch.full((1,3,h,width),0.25)
        for mode in ("nearest-exact","bilinear","bicubic"):
            kw = {} if mode=="nearest-exact" else {"align_corners":False,"antialias":False}
            res = F.interpolate(constant,size=(h*r,width*r),mode=mode,**kw)
            assert tuple(res.shape)==(1,3,h*r,width*r)
            assert (res-0.25).abs().max().item() <= 1e-6
    step = torch.tensor([0.,0.,1.,1.]).reshape(1,1,1,4)
    linear = F.interpolate(step,size=(r,4*r),mode="bilinear",align_corners=False)
    expected = ([0,0,0,.25,.75,1,1,1] if r==2 else
                [0,0,0,0,0,0,.125,.375,.625,.875,1,1,1,1,1,1])
    torch.testing.assert_close(linear[0,0,0],torch.tensor(expected),atol=1e-6,rtol=0)
    cubic = F.interpolate(step,size=(r,4*r),mode="bicubic",align_corners=False)
    results["scales"][str(r)]={"shape":list(out.shape),"icnr_max_error":0.0,
        "phase_gain_spread":max(means)-min(means),"bilinear_step":expected,
        "bicubic_step_min":cubic.min().item(),"bicubic_step_max":cubic.max().item()}
ones=torch.ones(1,1,5,5)
box=torch.ones(1,1,3,3)/9
zero=F.conv2d(ones,box,padding=1)
rep=F.conv2d(F.pad(ones,(1,1,1,1),mode="replicate"),box)
assert abs(zero[0,0,0,0].item()-4/9)<1e-6
assert abs(zero[0,0,0,2].item()-6/9)<1e-6
assert (rep-1).abs().max().item()<1e-6
tc=F.conv_transpose2d(torch.ones(1,1,7,7),torch.ones(1,1,3,3),stride=2,padding=1,output_padding=1)
assert tuple(tc.shape)==(1,1,14,14)
assert set(tc[0,0,2:12,2:12].unique().tolist())=={1.,2.,4.}
results["zero_pad_corner"]=zero[0,0,0,0].item()
results["transpose_interior_values"]=tc[0,0,2:12,2:12].unique().tolist()
results["status"]="passed"
print(json.dumps(results,sort_keys=True))
```

## 5. Reproducible comparison and resource assumptions

The following is a **future experiment protocol**, not executed training or latency evidence. Implementation requires Wave 2 exit and A019 reconciliation. Use original generated fixtures only until A018 accepts source/asset manifests. Freeze source revision, environment versions, shape, dtype, contiguous layout, padding and initialization. Report operator-only and whole-model costs separately.

For a head with F=32,C=3,k=3,N=1,LR=180x320, one MAC is a multiply-accumulate; biases, interpolation, shuffle copies, activations and memory traffic are excluded from the MAC count. This is arithmetic accounting, not a latency estimate:

| Head | Parameters with bias | Conv MACs at 2x | Conv MACs at 4x |
| --- | ---: | ---: | ---: |
| H-SP | Cr²(Fk²+1): 3,468 / 13,872 | 199,065,600 | 796,262,400 |
| H-RN / H-RL | C(Fk²+1): 867 | 199,065,600 | 796,262,400 |
| H-CN | C(Fk²+1): 867 | 49,766,400 | 49,766,400 |

Same k and F yield equal convolution MACs for H-SP and resize-convolution, despite H-SP's r² higher parameter count. They have different receptive fields in HR units and different memory access. At this shape the float32 pre-shuffle RGB tensor occupies 2.63671875 MiB (2x), 10.546875 MiB (4x); the explicitly materialized HR F=32 resize tensor occupies 28.125 / 112.5 MiB. These are named tensor storage estimates, not process peak memory. Input/output, scratch space and live temporaries add storage; backend fusion may change materialization. No operator is declared faster from these counts.

**Correctness gate:** run the supplied fixtures before benchmarking, requiring exact permutation and dimensional agreement, finite results, constant/interpolation error <=1e-6, ICNR equivalence <=1e-6, and sensitivity to the intentionally incorrect bias/phase cases. Record signed edge extrema rather than clamp before inspection. Add center/corner impulses, ramps and periodic textures from section 4 to the implementation acceptance suite.

**Operator latency plan:** CPU only, one intra-op and one inter-op thread, float32 NCHW, eval/inference mode, preallocated inputs, no file I/O or preprocessing in the timed region. Compare LR sizes 32x32,180x320,360x640 at 2x/4x; declare output sizes and skip any allocation beyond the authorized envelope. Record CPU model, OS, Torch build, backend flags, affinity if controlled and other load. Use 10 warmups, then 5 blocks of 20 calls per operator; report all block means plus median/min/max, not frame-rate claims. Include complete interpolation+pad+conv or conv+shuffle calls, including their allocations; report isolated shuffle only as supplemental data. Alternate candidate order by a recorded seed. Cap the entire timing session at 60 seconds and abort honestly with partial counts if exceeded. Report cold-start separately if measured. Do not infer GPU, Vulkan or engine latency from CPU timings.

**Learning ablation plan:** fix a small common trunk `Conv(3,32,3)-ReLU-Conv(32,32,3)-ReLU`, replication padding, no normalization/dropout, and train direct-output heads H-SP-independent, H-SP-ICNR, H-RN, H-RL and H-CN at both scales. This is an equal-update comparison, not equal-parameter or equal-receptive-field attribution. H-SP, H-RN and H-RL share the stated head convolution MAC count; H-CN uses fewer head MACs, as the table shows. Separate any parameter-matched study. Use seeds 0,1,2, 100 updates maximum each, batch 4, LR crops 16x16, fixed ordered original synthetic pairs, Adam lr=1e-3, betas=(0.9,0.999), epsilon=1e-8, weight_decay=0, MSE in the agreed linear domain. Fix train/validation seeds and hashes, forbid validation selection of initialization/hyperparameters, and record exact generator/degradation/target geometry before running. A019 must reconcile these budgets with A012 and remaining authorized time; stop at 120 CPU wall seconds per candidate/seed or the stricter campaign remainder. Interrupted runs are partial; equal-update results require every compared run to reach the same update count.

**Exact proposed synthetic pairing:** for each scale independently, create 48 training and 12 validation RGB targets of size S by S, S=16r. Use NumPy `Generator(PCG64(seed))`, seed 202600 for training and 202601 for validation; visit images j in ascending order. For each image draw, in this order: RGB background uniformly in [0,0.25), RGB foreground uniformly in [0.75,1), integer delta uniformly from {-2,-1,0,1,2}, integer frequency index from {0,1,2,3} selecting f in {1,2,4,8}, scalar phase uniformly in [0,1), integer impulse y then x in [0,S). Draw every field even if unused by that class. With integer x,y in [0,S), set scalar mask m by j mod 6: 0 -> constant 0.5; 1 -> x/(S-1); 2 -> indicator(x>=floor(S/2)+delta); 3 -> indicator(x+y>=S-1+delta); 4 -> 0.5+0.5*sin(2*pi*(f*x/S+phase)); 5 -> indicator(x=impulse_x and y=impulse_y). Set target RGB to background+(foreground-background)*m, compute in float64 then cast target to float32. Each LR pixel is the float64 arithmetic mean of its corresponding nonoverlapping r by r block of that float32 HR target, then cast to float32. This pairs pixel footprints with the half-pixel convention and does not recover details lost by averaging. Process batch update t using indices (4t+i) mod 48, i=0,...,3, without augmentation. Save generator/environment versions and actual array SHA256 hashes. These are proposed original fixtures, not an acquired dataset or a performed training run. A019 can revise this design before execution with a recorded rationale; cross-candidate data must remain identical.

Report held-out MSE, PSNR with declared range=1 and infinity for zero MSE, border-band error separately (width r HR pixels), D on constant fixtures, maximum edge overshoot/undershoot, and seed-wise outcomes. Disqualify shape/NaN failures; flag phase diagnostic above 1e-4 on controlled constants or edge overshoot above 0.05 in range-one fixtures as predeclared artifact regressions, not universal perceptual thresholds. Do not promote a candidate on less than 1% relative MSE improvement over H-RN across all three seeds unless A019 predeclares another criterion; additionally require no artifact regression and measured latency <=1.25x H-RN on the same host. These are proposed decision thresholds, not findings. A small synthetic run can establish plumbing and falsify an operator choice; it cannot establish real-image quality, temporal stability or production performance.

## 6. Evidence, references and incorporation boundary

The executed block's full observed output is retained in `.agents/reports/agents/013.json`. Index and initialization tests establish limited operator identities on tiny CPU tensors; they are not training or perceptual benchmarks. The report distinguishes actual checks, proposed protocols and untested cases. The source register is `research/references/subpixel_upsampling.json`.

R1/R3/R6 are official PyTorch 2.15 operator documentation; R2 is the authors' ESPCN paper; R4 is the authors' ICNR paper; R5 is the authors' primary Distill investigation. Links were browsed on 2026-12-01. All prose, equations, tables and fixture code here are independently authored. No external code, figures, data or weights were copied or acquired. Citation/reading does not confer permission to redistribute artifacts; code, model and dataset acquisition remains blocked pending artifact-specific A018 review. Paper-reported accuracy, convergence and hardware throughput are not RePixel measurements.
