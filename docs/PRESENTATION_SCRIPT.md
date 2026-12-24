# Presentation Script (Khmer with English technical keywords)

**Deck:** `ReSort_AI_Presentation_KH.pptx` (13 slides + PDF backup)  
**Target time:** 12–14 minutes including a 3-minute live demo  
**Goal:** cover all rubric sections clearly; keep English keywords (Artificial Intelligence, Deep Learning, Computer Vision, Object Detection, YOLO, Dataset, Training, Validation, Precision, Recall, F1-score, mAP).

---

## Timing plan

| Slide | Content | Time | Cumulative |
|---|---|---:|---:|
| 1 | Cover | 0:30 | 0:30 |
| 2 | Problem & solution | 0:45 | 1:15 |
| 3 | Objectives & research questions | 0:40 | 1:55 |
| 4 | Related work / YOLO26 background | 0:50 | 2:45 |
| 5 | Methodology & pipeline | 1:00 | 3:45 |
| 6 | Dataset & preprocessing | 1:00 | 4:45 |
| 7 | Model selection — YOLO26n | 0:55 | 5:40 |
| 8 | Training process | 0:50 | 6:30 |
| 9 | Evaluation metrics | 0:50 | 7:20 |
| 10 | Results & analysis | 1:30 | 8:50 |
| 11 | System implementation (5 screens) | 1:00 | 9:50 |
| 12 | Limitations & future work | 0:50 | 10:40 |
| 13 | Conclusion + transition to demo | 0:40 | 11:20 |
| Demo | Live app (image → video → webcam → history) | 3:00 | 14:20 |

---

## Slide-by-slide script

### Slide 1 — Cover (0:30)
> សួស្តីលោកគ្រូ អ្នកគ្រូ និងមិត្តភក្តិទាំងអស់។ ខ្ញុំឈ្មោះ **Loun Siven**។ ថ្ងៃនេះខ្ញុំនឹងបង្ហាញគម្រោងបញ្ចប់ការសិក្សារបស់ខ្ញុំ មានចំណងជើងថា **“Smart Garbage Classification Using YOLO26n”** ឬ **ReSort AI**។ គម្រោងនេះជាប្រព័ន្ធប្រើ **Artificial Intelligence**, **Deep Learning** និង **Computer Vision** ដើម្បីរកឃើញ ចាត់ថ្នាក់ និងរាប់វត្ថុសំរាមពីរូបភាព វីដេអូ និង **Live Webcam**។

### Slide 2 — Problem & Solution (0:45)
> បញ្ហាចម្បងគឺការបែងចែកសំរាមដោយដៃ យឺត អស់កម្លាំង និងមានកំហុស។ បើយើងប្រើតែ **Image Classification** ធម្មតា វាមិនអាចប្រាប់ទីតាំង **Bounding Box** និងចំនួនវត្ថុក្នុងរូបតែមួយបានទេ។ ដូច្នេះ **ReSort AI** ប្រើ **YOLO26n Object Detection** ដែលរកឃើញវត្ថុច្រើនក្នុងពេលតែមួយ បង្ហាញ **Class**, **Confidence** និងចាត់ថ្នាក់ជា 6 ក្រុមវត្ថុធាតុ ព្រមទាំងរក្សាទុក **History** និង **CSV**។

### Slide 3 — Objectives & Research Questions (0:40)
> គោលបំណងរបស់ខ្ញុំមាន 5 ចំណុច៖ ទី១ រៀបចំ **Dataset** ជាទម្រង់ YOLO និងធ្វើ **Preprocessing**។ ទី២ **Fine-tune** ម៉ូដែល **YOLO26n** ពី Pretrained COCO។ ទី៣ វាយតម្លៃដោយ **Precision, Recall, F1-score និង mAP**។ ទី៤ បង្កើតកម្មវិធី Desktop ដែលគាំទ្រ Image, Video, Webcam និង History។ ទី៥ វិភាគលទ្ធផល និងដាក់ឱ្យប្រើប្រាស់បានជាក់ស្តែង។ សំណួរស្រាវជ្រាវសំខាន់គឺ តើ YOLO26n អាចរកឃើញសំរាម 6 Class បានល្អប៉ុណ្ណា តើ **mAP** និង **F1-score** បានប៉ុន្មាន និងតើវាដំណើរការលើ **CPU** បានលឿនគ្រប់គ្រាន់ដែរឬទេ។

### Slide 4 — Related Work / Background (0:50)
> នៅក្នុង **Object Detection** មានវិធីសាស្ត្រពីរក្រុមធំ៖ **Two-stage** ដូចជា Faster R-CNN ដែលត្រឹមត្រូវខ្ពស់តែយឺត និង **One-stage** ដូចជា **YOLO** ដែលទស្សន៍ទាយ Box និង Class ក្នុងជំហានតែមួយ។ យើងជ្រើសរើសគ្រួសារ **YOLO** ព្រោះសមស្របនឹងការងារពេលវេលាពិត។ **YOLO26** មានភាពប្រសើរឡើងដូចជា **DFL-free**, **End-to-end NMS-free**, **ProgLoss + STAL** សម្រាប់វត្ថុតូច និង **MuSGD Optimizer**។ ខ្ញុំប្រើ **Transfer Learning** ពី COCO Pretrained ដើម្បីកាត់បន្ថយពេល និងទិន្នន័យត្រូវការ។

### Slide 5 — Methodology & Pipeline (1:00)
> នេះជា **Flowchart** របស់ប្រព័ន្ធ៖ ចាប់ពី **Input** ជារូបភាព វីដេអូ ឬ Webcam បន្ទាប់មក **Preprocessing** ដោយ Resize 640 សម្រាប់រូបភាព និង 480 សម្រាប់ Stream បន្ទាប់មកបញ្ចូលទៅ **YOLO26n Detector** ដែលបាន Fine-tune លើ 6 Class។ បន្ទាប់មក **Post-processing** កំណត់ **Confidence ≥ 0.25** និង **NMS** រួចបម្លែងទៅជា **Material Mapping** 6 ក្រុម ហើយបង្ហាញលើ UI ជាមួយ Box, Count, Confidence និងរក្សាទុកក្នុង History/CSV។

### Slide 6 — Dataset & Preprocessing (1:00)
> **Dataset** មកពី **GARBAGE CLASSIFICATION 3** លើ Roboflow ចែកចាយតាម Hugging Face មាន **10,464 រូបភាព** និង **74,090 Bounding Boxes** ចែកជា 6 Class៖ biodegradable, cardboard, glass, metal, paper និង plastic ជាមួយអាជ្ញាប័ណ្ណ CC BY 4.0។ យើងបម្លែងពី COCO JSON ទៅ **YOLO TXT** ជាទម្រង់ `class cx cy w h` បែងចែកទិន្នន័យជា Train/Val/Test បែប **Stratified 70/15/15** ព្រោះ Split ដើមមានការមិនស៊ីគ្នា ហើយដាក់ Augmentation ដូចជា Mosaic, Flip, Scale និង Color Jitter។ ចំណុចលំបាកមួយគឺ **Class Imbalance** ដោយ biodegradable មានដល់ 61% នៃ Boxes។

### Slide 7 — Model Selection YOLO26n (0:55)
> ខ្ញុំជ្រើសរើស **YOLO26n** ព្រោះវាជា Single-stage Detector ទំនើប ស្រាល ប្រហែល **2.4M parameters** និង **5.5 GFLOPs** សមស្របសម្រាប់ CPU និង Edge Device។ វាមានសមត្ថភាពរកឃើញវត្ថុច្រើនក្នុងរូបតែមួយ ជាមួយ Bounding Box និង Confidence។ យើងចាប់ផ្តើមពី COCO Pretrained រួច **Fine-tune** លើ Dataset សំរាម 6 Class។ ម៉ូដែលចាស់ក្នុង Repo គឺ YOLO11n 42 Class ដូច្នេះខ្ញុំបានរៀបចំ Pipeline ថ្មីដើម្បីឱ្យត្រូវនឹងចំណងជើងគម្រោង។

### Slide 8 — Training Process (0:50)
> ការបណ្តុះបណ្តាលធ្វើឡើងដោយ **Fine-tune** ពី `yolo26n.pt` (COCO Pretrained) លើ Dataset 6 Class។ ការកំណត់សំខាន់ៗសម្រាប់ Full Training៖ ទំហំ 416×416, 50 Epochs ជាមួយ Early Stopping, Batch 32 និងធ្វើលើ **NVIDIA T4 GPU** តាម Google Colab។ ខ្ញុំក៏បានដំណើរការ Preliminary **CPU** Fine-tune ចំនួន 12 Epochs លើរូបភាព 600 (320×320, Freeze 10 layers) ដើម្បីផ្ទៀងផ្ទាត់ Pipeline ទាំងមូល ហើយ **best.pt** ត្រូវបានរក្សាទុកតាម **Validation** ជាមួយ Loss Curve, PR Curve និង Confusion Matrix។

### Slide 9 — Evaluation Metrics (0:50)
> ដើម្បីវាយតម្លៃយើងប្រើ **Precision** វាស់ថាក្នុងចំណោមអ្វីដែលរកឃើញ មានប៉ុន្មានត្រឹមត្រូវ។ **Recall** វាស់ថាក្នុងចំណោមវត្ថុពិត រកឃើញបានប៉ុន្មាន។ **F1-score** ជាមធ្យមអាម៉ូនិករវាង Precision និង Recall។ **mAP@0.5** គឺ Mean Average Precision នៅ IoU ≥ 0.5 ហើយ **mAP@0.5:0.95** គឺតឹងរ៉ឹងជាង ដោយគិតមធ្យមលើ IoU ចាប់ពី 0.5 ដល់ 0.95។ **Confusion Matrix** បង្ហាញថា Class ណាត្រូវច្រឡំគ្នា។

### Slide 10 — Results & Analysis (1:30)
> នេះជាលទ្ធផល **Preliminary CPU Fine-tune** លើ Validation Set (240 រូបភាព, 2,192 Boxes, 6 Class)៖ **Precision = 0.507**, **Recall = 0.281**, **F1-score = 0.362**, **mAP@0.5 = 0.341** និង **mAP@0.5:0.95 = 0.244**។ លើ Test Set (240 រូបភាព, 730 Boxes; គ្មាន Class glass ក្នុង Split ដើម) ទទួលបាន **F1-score = 0.398** និង **mAP@0.5 = 0.355**។ Class ដែលល្អបំផុតគឺ **glass** (mAP@0.5 = 0.562, F1 = 0.589) និង **biodegradable** (mAP@0.5 = 0.490, F1 = 0.512)។ Class ខ្សោយលើ Validation គឺ **plastic** (មានតែ 49 Boxes) និង **paper** (13 Boxes) ដោយសារ **Class Imbalance** និងទិន្នន័យតិច។ តារាងខាងឆ្វេងបង្ហាញ P/R/F1/mAP50 តាម Class ហើយក្រាបខាងស្តាំបង្ហាញ F1 និង mAP@0.5។ លើ CPU ការរកឃើញប្រហែល 0.1–0.5 វិនាទីក្នុងមួយរូបភាព ហើយ mAP នៅ Epoch 12 កំពុងកើនឡើង ដូច្នេះការបណ្តុះបណ្តាលបន្ថែមលើ GPU នឹងធ្វើឱ្យប្រសើរឡើងបន្ថែម។

### Slide 11 — System Implementation (1:00)
> ប្រព័ន្ធមាន 5 ផ្នែកសំខាន់ៗ ដូចក្នុង Figma៖ **Dashboard** បង្ហាញស្ថិតិ និង Recent Activity; **Image Detection** អាច Upload រូបភាព ហើយបង្ហាញ Box, Class, Confidence; **Video Detection** ដំណើរការវីដេអូជាមួយ Progress និង Peak Objects; **Live Webcam** ធ្វើ Real-time Detection ជាមួយ FPS និងថតវីដេអូ; និង **Detection History** មាន Search, Filter, Details និង Export CSV។ កម្មវិធីជ្រើស CPU/GPU ដោយស្វ័យប្រវត្តិ និងដំណើរការបានដោយមិនត្រូវការអ៊ីនធឺណិត។

### Slide 12 — Limitations & Future Work (0:50)
> ដែនកំណត់សំខាន់ៗមាន៖ **Class Imbalance**, **Domain Shift** រវាងរូបភាពអ៊ីនធឺណិតនិងសំរាមពិត, **Annotation Noise**, គ្មាន Object Tracking, និង CPU Latency។ សម្រាប់ការអភិវឌ្ឍបន្ថែម ខ្ញុំនឹងបន្ថែមទិន្នន័យ Class តិច បណ្តុះបណ្តាលយូរជាងលើ GPU សាកល្បង **ONNX/OpenVINO/INT8** សម្រាប់ Edge, បន្ថែម **Object Tracking** និងប្រមូលទិន្នន័យសំរាមក្នុងស្រុក។

### Slide 13 — Conclusion + Demo transition (0:40)
> សរុបមក **ReSort AI** គឺជាប្រព័ន្ធចាត់ថ្នាក់សំរាមដោយ **YOLO26n Object Detection** ដែលគ្របដណ្តប់ពី **Dataset → Preprocessing → Training → Validation → Evaluation** ដល់ការបង្ហាញលើ UI ជាមួយ Image, Video, Live Webcam និង History។ សូមអរគុណ! ឥឡូវនេះខ្ញុំសូមធ្វើ **Live Demo** ហើយបន្ទាប់មកត្រៀមឆ្លើយសំណួរ។

---

## Live demo script (3 minutes)

> ខ្ញុំនឹងបង្ហាញ 4 ជំហាន៖ (1) **Image Detection** — Upload `demo_media/images/demo_06_plasticx2.jpg` (Plastic ×2) និង `demo_media/images/demo_07_biodegradablex1-glassx1.jpg` (Organic ×1 + Glass ×1) បង្ហាញ Bounding Box, Class, Confidence, Total និង Material Summary។ (2) **Video Detection** — Upload `demo_media/demo_garbage.mp4` បង្ហាញ Progress, Peak Objects និងការរក្សាទុក History។ (3) **Live Webcam** — ចុច Start Webcam យកដបប្លាស្ទិក/កំប៉ុង/ក្រដាសមកបង្ហាញ រួចចុច Stop Webcam ដើម្បីរក្សាទុក Session។ (4) **Detection History** — បង្ហាញបញ្ជី Session ថ្មីៗ, Search/Filter, Double-click Details និង Export CSV។

**If webcam fails:** stay calm, say “I have a recorded backup for the webcam step,” switch to the prepared recording/screenshots, then continue to History. Never debug for more than 20 seconds in front of the class.

---

## Q&A quick answers (English keywords kept)

**Q1: Why YOLO26n, not YOLO11n or Faster R-CNN?**  
> YOLO26n is the newest lightweight single-stage detector in the YOLO family, with about 2.4M parameters and 5.5 GFLOPs, so it fits CPU/edge deployment. Faster R-CNN is two-stage and slower; a classifier cannot localise or count multiple objects. The old repo used YOLO11n, so I added a YOLO26n fine-tuning and evaluation pipeline to match the project title.

**Q2: What is the difference between Precision, Recall, F1 and mAP?**  
> Precision = TP/(TP+FP) (correctness of detections); Recall = TP/(TP+FN) (coverage of real objects); F1 is their harmonic mean; mAP averages Average Precision over classes at IoU thresholds (mAP@0.5 and stricter mAP@0.5:0.95).

**Q3: Did you train the model yourself?**  
> I used COCO-pretrained YOLO26n as a starting point (transfer learning) and fine-tuned it on the public 6-class garbage dataset with my own training script/Colab notebook. I recorded epochs, batch size, hardware, and evaluation metrics; the dataset and base weights are cited, and the app/evaluation pipeline are my own work.

**Q4: Why is mAP not perfect / what are the failure cases?**  
> The dataset has class imbalance (biodegradable ~61% of boxes), noisy/overlapping annotations, and domain shift from web images to real camera scenes. Small or occluded objects and minority classes (paper/plastic/cardboard) are harder. More balanced data, longer GPU training and augmentation would improve it.

**Q5: What if there is no internet or no GPU during the demo?**  
> The model, dataset samples and history run locally; the app auto-selects CPU when CUDA is unavailable. CPU inference is roughly 0.1–0.3 s per image and a few FPS for webcam at 480 px.

**Q6: How is the object count for video/webcam computed?**  
> For each analysed frame we get detections; the saved session summary uses the peak-object frame snapshot so total objects equals the sum of material counts and item counts. We do not track objects across frames yet (future work: ByteTrack).
