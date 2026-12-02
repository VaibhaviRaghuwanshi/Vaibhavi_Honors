"""A small Physics-Informed Neural Network for the SEIR differential equations."""

import numpy as np


def train_seir_pinn(epochs=1500, learning_rate=0.01, seed=42):
    """Fit S(t), E(t), I(t), R(t) with data and differential-equation losses.

    Returns the trained PyTorch model and a short loss history. Uses normalized
    population fractions, so its predictions range roughly from zero to one.
    """
    try:
        import torch
        from torch import nn
    except ImportError as error:
        raise RuntimeError("Install torch from requirements-optional.txt for Unit V") from error

    torch.manual_seed(seed)
    beta, sigma, gamma = 0.42, 1 / 3, 1 / 6
    class SEIRNetwork(nn.Module):
        def __init__(self):
            super().__init__()
            self.layers = nn.Sequential(nn.Linear(1, 32), nn.Tanh(),
                                        nn.Linear(32, 32), nn.Tanh(),
                                        nn.Linear(32, 4), nn.Softmax(dim=1))

        def forward(self, time):
            return self.layers(time)

    model = SEIRNetwork()
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    time = torch.linspace(0, 1, 100).reshape(-1, 1).requires_grad_(True)
    # A simple Euler-generated reference trajectory gives the network a data loss.
    observed = np.zeros((100, 4), dtype=np.float32)
    observed[0] = [0.99, 0.005, 0.005, 0.0]
    step = 1 / 99
    for index in range(1, len(observed)):
        susceptible, exposed, infectious, recovered = observed[index - 1]
        changes = np.array([-beta*susceptible*infectious,
                            beta*susceptible*infectious-sigma*exposed,
                            sigma*exposed-gamma*infectious, gamma*infectious])
        observed[index] = np.clip(observed[index - 1] + step * changes, 0, 1)
    reference = torch.tensor(observed)
    loss_history = []
    for epoch in range(epochs):
        prediction = model(time)
        residuals = []
        for state_index, derivative in enumerate([
            -beta * prediction[:, 0:1] * prediction[:, 2:3],
            beta * prediction[:, 0:1] * prediction[:, 2:3] - sigma * prediction[:, 1:2],
            sigma * prediction[:, 1:2] - gamma * prediction[:, 2:3],
            gamma * prediction[:, 2:3],
        ]):
            actual_derivative = torch.autograd.grad(
                prediction[:, state_index:state_index + 1], time,
                grad_outputs=torch.ones_like(prediction[:, state_index:state_index + 1]),
                create_graph=True, retain_graph=True)[0]
            residuals.append((actual_derivative - derivative).square().mean())
        physics_loss = torch.stack(residuals).mean()
        data_loss = (prediction - reference).square().mean()
        loss = data_loss + physics_loss
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if epoch % max(1, epochs // 10) == 0:
            loss_history.append(float(loss.detach()))
    return model, loss_history
