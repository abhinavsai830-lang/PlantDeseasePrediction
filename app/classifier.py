import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import os

def get_device():
    if torch.backends.mps.is_available():
        return torch.device('mps')
    elif torch.cuda.is_available():
        return torch.device('cuda')
    return torch.device('cpu')


class ResNetClassifier:
    def __init__(self, model_path, class_names):
        self.device = get_device()
        self.class_names = class_names

        self.model = models.resnet50(pretrained=False)
        num_ftrs = self.model.fc.in_features
        self.model.fc = nn.Linear(num_ftrs, len(class_names))
        self.model.load_state_dict(torch.load(model_path, map_location=self.device))
        self.model.to(self.device)
        self.model.eval()

        self.transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406],
                                 [0.229, 0.224, 0.225])
        ])

    def predict(self, image):
        image = Image.fromarray(image)
        img = self.transform(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            output = self.model(img)
            probs = torch.softmax(output, dim=1)
            conf, pred = torch.max(probs, 1)

        return self.class_names[pred.item()], conf.item()