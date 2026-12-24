ReSort AI — Smart Garbage Classification (YOLO Object Detection)
================================================================

HOW TO RUN
    cd garbage_ai
    pip install -r requirements.txt
    python app.py

QUICK DEMO FILES (included in samples/):
    demo_1_orig.png ... demo_8_orig.png  (images with many garbage objects)
    sample_waste_video.mp4               (short test video)

FEATURES (sidebar)
    1. Dashboard          – simple overview: total detections, total objects, most detected material,
                            garbage categories and recent activity
    2. Image Detection    – upload an image → box on every garbage object + result data
    3. Video Detection    – upload a video → every analysed frame is boxed, live progress
    4. Live Webcam        – real-time detection with webcam (also records result to outputs/)
    5. Detection History  – all sessions saved, search/filter, double-click details, Export CSV

WHAT THE APP SHOWS (detection results)
    - Total objects found in the image/frame (and peak objects for video/webcam)
    - Specific detected item class for each box (e.g. Plastic bottle, Plastic bag, Aluminum can,
      Glass bottle, Cardboard, Tin, Organic ...)  + confidence %
    - Material summary counts: Plastic ×n, Glass ×n, Metal ×n, Paper & Cardboard ×n,
      Organic ×n, Other ×n  (e.g. Plastic 2, Metal 4, Total 6)
    - Inference time (image) / FPS & session time (webcam) / progress (video)
    - Recycling tip for the top material
    - Every session saved to Detection History (history.json) and Export CSV (history.csv)

MODEL
    models/waste_classification_yolo11n.pt   (5.3 MB)
    Ultralytics YOLO11n fine-tuned on 42 waste item classes (2.59M params, 6.5 GFLOPs)
    Source: Hugging Face – Ank0805/waste-classification (MIT license)
    Class names: Aerosols, Aluminum can, Aluminum caps, Cardboard, Cellulose, Ceramic,
      Combined plastic, Container for household chemicals, Disposable tableware, Electronics,
      Foil, Furniture, Glass bottle, Iron utensils, Liquid, Metal shavings, Milk bottle,
      Organic, Paper bag, Paper cups, Paper shavings, Paper, Papier mache, Plastic bag,
      Plastic bottle, Plastic can, Plastic canister, Plastic caps, Plastic cup, Plastic shaker,
      Plastic shavings, Plastic toys, Postal packaging, Printing industry, Scrap metal,
      Stretch film, Tetra pack, Textile, Tin, Unknown plastic, Wood, Zip plastic bag
    Confidence threshold: 0.25
    The 42 item classes are grouped in app.py into 6 material categories:
      Plastic, Glass, Metal, Paper & Cardboard, Organic, Other

FILES SAVED AT RUNTIME
    history.json           all detection sessions (Dashboard & History)
    history.csv            exported via "Export CSV"
    outputs/               webcam recordings

CONTINUE TRAINING (FINE-TUNE) WITH YOUR OWN DATA
    See train_garbage.py for full instructions.
    The bundled model already works for the demo. To adapt it to your own labeled dataset:
        python train_garbage.py --data dataset/data.yaml --epochs 20 --batch 8 --device 0
    Training requires running epochs (cannot update the model without training).
    On a GPU (e.g. Google Colab T4) 20 epochs is fast; on CPU use fewer epochs / smaller data.
    After training copy runs/train/weights/best.pt to models/waste_classification_yolo11n.pt.

PRESENTATION
    ReSort_AI_Presentation.pptx   (11 slides; screenshots used are in screenshots/)

TIPS FOR DEMO
    - Image: samples/demo_1_orig.png  → Plastic 2, Metal 4, Total 6 (specific items listed)
    - Video: samples/sample_waste_video.mp4
    - Webcam: show bottles / cans / paper in good light; press Stop Webcam to save session
