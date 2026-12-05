from dataclasses import dataclass
from enum import Enum


class RoutingStrategy(str, Enum):

    ECONOMY = "economy"
    PERFORMANCE = "performance"
    SPEED = "speed"
    BALANCED = "balanced"


@dataclass(frozen=True)
class RoutingWeights:

    quality: float
    cost: float
    latency: float
    reliability: float


ROUTING_POLICIES = {

    RoutingStrategy.ECONOMY: RoutingWeights(
        quality=0.25,
        cost=0.45,
        latency=0.15,
        reliability=0.15,
    ),

    RoutingStrategy.PERFORMANCE: RoutingWeights(
        quality=0.60,
        cost=0.10,
        latency=0.10,
        reliability=0.20,
    ),

    RoutingStrategy.SPEED: RoutingWeights(
        quality=0.20,
        cost=0.10,
        latency=0.55,
        reliability=0.15,
    ),

    RoutingStrategy.BALANCED: RoutingWeights(
        quality=0.40,
        cost=0.25,
        latency=0.20,
        reliability=0.15,
    ),
}
