import torch
import numpy as np
import cv2


class GradCAM:
    def __init__(self, model):

        self.model = model
        self.gradients = None
        self.activations = None

        # choose last convolution layer automatically
        target_layer = None

        for name, module in self.model.named_modules():
            if isinstance(module, torch.nn.Conv2d):
                target_layer = module

        self.target_layer = target_layer

        target_layer.register_forward_hook(self.save_activation)
        target_layer.register_full_backward_hook(self.save_gradient)


    def save_activation(self, module, input, output):
        self.activations = output


    def save_gradient(self, module, grad_input, grad_output):
        self.gradients = grad_output[0]


    def generate(self, input_tensor, class_idx, original_image):

        self.model.zero_grad()

        output = self.model(input_tensor)

        score = output[0, class_idx]

        score.backward()

        gradients = self.gradients[0]
        activations = self.activations[0]

        weights = torch.mean(gradients, dim=(1, 2))

        cam = torch.zeros(activations.shape[1:], dtype=torch.float32)

        for i, w in enumerate(weights):
            cam += w * activations[i]

        cam = torch.relu(cam)

        cam = cam.detach().cpu().numpy()

        cam = cv2.resize(cam, (original_image.shape[1], original_image.shape[0]))

        cam = (cam - cam.min()) / (cam.max() - cam.min())

        heatmap = cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET)

        overlay = cv2.addWeighted(original_image, 0.6, heatmap, 0.4, 0)

        return overlay