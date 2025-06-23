from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments, Trainer
from peft import get_peft_model, LoraConfig, TaskType

model_name = "your-gemma-model"  # Reemplaza con tu modelo base
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(model_name)

peft_config = LoraConfig(
    r=8,
    lora_alpha=32,
    target_modules=["q_proj", "v_proj"],
    lora_dropout=0.1,
    bias="none",
    task_type=TaskType.CAUSAL_LM
)
model = get_peft_model(model, peft_config)


def preprocess_function(examples):
    inputs = [f"Genera título y descripción para: {prompt}\nTítulo:"
              for prompt in examples["instruction"]]
    targets = [f"{title}\nDescripción: {desc}\n"
               for title, desc in zip(examples["title"], examples["description"])]

    model_inputs = tokenizer(inputs, truncation=True, max_length=512)
    labels = tokenizer(targets, truncation=True, max_length=512)

    model_inputs["labels"] = labels["input_ids"]
    return model_inputs


dataset = load_dataset("json", data_files="datos_instruct.jsonl")
tokenized_dataset = dataset.map(preprocess_function, batched=True)

training_args = TrainingArguments(
    output_dir="./finetuned_gemma",
    per_device_train_batch_size=4,
    num_train_epochs=3,
    logging_dir="./logs",
    save_strategy="epoch",
    learning_rate=5e-5,
    fp16=True,
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized_dataset["train"],
)

trainer.train()
model.save_pretrained("./finetuned_gemma")
tokenizer.save_pretrained("./finetuned_gemma")