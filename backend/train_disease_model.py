
import json
from pathlib import Path

import numpy as np
import tensorflow as tf
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import classification_report, confusion_matrix

# ---------------- CONFIGURATION ----------------

DATASET_DIR = Path(
    r"C:\Users\ADMIN\Downloads\Chili Leaf Disease Original Dataset"
    r"\Chili Leaf Disease Original Dataset"
)

OUTPUT_DIR = Path(__file__).parent / "models"
MODEL_PATH = OUTPUT_DIR / "chilli_disease_model.keras"
LABELS_PATH = OUTPUT_DIR / "class_labels.json"

IMAGE_SIZE = (160, 160)
BATCH_SIZE = 16
EPOCHS = 8
SEED = 42

tf.keras.utils.set_random_seed(SEED)
AUTOTUNE = tf.data.AUTOTUNE

# ---------------- CHECK DATASET ----------------

if not DATASET_DIR.is_dir():
    raise FileNotFoundError(f"Dataset folder not found: {DATASET_DIR}")

class_names = sorted(
    folder.name
    for folder in DATASET_DIR.iterdir()
    if folder.is_dir()
)

if len(class_names) < 2:
    raise ValueError("Expected at least two class folders.")

extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
paths = []
labels = []

for label, class_name in enumerate(class_names):
    class_dir = DATASET_DIR / class_name

    for path in class_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() in extensions:
            paths.append(str(path))
            labels.append(label)

paths = np.array(paths)
labels = np.array(labels, dtype=np.int32)

if len(paths) == 0:
    raise ValueError("No supported images were found.")

print("\nClasses:")
for index, name in enumerate(class_names):
    print(f"  {index}: {name} ({np.sum(labels == index)} images)")

print(f"\nTotal images: {len(paths)}")

# 70% train, 15% validation, 15% test.
# Stratification preserves approximate class proportions.
train_paths, remaining_paths, train_y, remaining_y = train_test_split(
    paths,
    labels,
    test_size=0.30,
    random_state=SEED,
    stratify=labels,
)

val_paths, test_paths, val_y, test_y = train_test_split(
    remaining_paths,
    remaining_y,
    test_size=0.50,
    random_state=SEED,
    stratify=remaining_y,
)

print(
    f"Split sizes: train={len(train_paths)}, "
    f"validation={len(val_paths)}, test={len(test_paths)}"
)

# ---------------- IMAGE PIPELINE ----------------

def load_image(path, label):
    image_bytes = tf.io.read_file(path)

    image = tf.image.decode_image(
        image_bytes,
        channels=3,
        expand_animations=False,
    )

    image.set_shape([None, None, 3])
    image = tf.image.resize(image, IMAGE_SIZE)
    image = tf.cast(image, tf.float32)

    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)

    return image, label


def make_dataset(file_paths, file_labels, training=False):
    dataset = tf.data.Dataset.from_tensor_slices(
        (file_paths, file_labels)
    )

    if training:
        dataset = dataset.shuffle(
            buffer_size=len(file_paths),
            seed=SEED,
            reshuffle_each_iteration=True,
        )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=AUTOTUNE,
    )

    dataset = dataset.batch(BATCH_SIZE)
    dataset = dataset.prefetch(AUTOTUNE)

    return dataset


train_ds = make_dataset(train_paths, train_y, training=True)
val_ds = make_dataset(val_paths, val_y)
test_ds = make_dataset(test_paths, test_y)

# Account for the unequal number of images per class.
weights = compute_class_weight(
    class_weight="balanced",
    classes=np.arange(len(class_names)),
    y=train_y,
)

class_weights = {
    index: float(weight)
    for index, weight in enumerate(weights)
}

# ---------------- BUILD MODEL ----------------

print("\nLoading MobileNetV2 pretrained weights...")
print("The first run may need internet to download ImageNet weights.")

base_model = tf.keras.applications.MobileNetV2(
    input_shape=(*IMAGE_SIZE, 3),
    include_top=False,
    weights="imagenet",
)

base_model.trainable = False

inputs = tf.keras.Input(shape=(*IMAGE_SIZE, 3))

# Keep the pretrained backbone in inference mode.
x = base_model(inputs, training=False)
x = tf.keras.layers.GlobalAveragePooling2D()(x)
x = tf.keras.layers.Dropout(0.25)(x)
outputs = tf.keras.layers.Dense(
    len(class_names),
    activation="softmax",
)(x)

model = tf.keras.Model(inputs, outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

model.summary()

# ---------------- TRAIN ----------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

callbacks = [
    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=3,
        restore_best_weights=True,
    ),
    tf.keras.callbacks.ModelCheckpoint(
        filepath=str(MODEL_PATH),
        monitor="val_loss",
        save_best_only=True,
    ),
]

print("\nStarting training...")

history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks,
)

# ---------------- FINAL TEST ----------------

print("\nEvaluating on the held-out test set...")
test_loss, test_accuracy = model.evaluate(test_ds, verbose=1)

print(f"\nTest loss: {test_loss:.4f}")
print(f"Test accuracy: {test_accuracy:.4f}")

probabilities = model.predict(test_ds, verbose=1)
predictions = np.argmax(probabilities, axis=1)

true_labels = np.concatenate(
    [labels.numpy() for _, labels in test_ds],
)

print("\nPer-class evaluation:")
print(
    classification_report(
        true_labels,
        predictions,
        labels=np.arange(len(class_names)),
        target_names=class_names,
        zero_division=0,
    )
)

print("Confusion matrix:")
print(confusion_matrix(true_labels, predictions))

# Save the mapping used by the prediction API.
with open(LABELS_PATH, "w", encoding="utf-8") as file:
    json.dump(
        {str(i): name for i, name in enumerate(class_names)},
        file,
        indent=2,
        ensure_ascii=False,
    )

print(f"\nModel saved to: {MODEL_PATH}")
print(f"Class labels saved to: {LABELS_PATH}")
print("\nBaseline training and evaluation finished.")
