from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .planning import PlanningError, TripRequest, plan_trip
from .serializers import TripRequestSerializer
from .services.tomtom import TomTomError
from .services.weather import WeatherError, WeatherRateLimited


@api_view(["POST"])
def plan(request):
    serializer = TripRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        result = plan_trip(TripRequest(**serializer.validated_data))
    except PlanningError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except TomTomError as exc:
        # TomTom answers 400 for requests it can't route (e.g. no road connection).
        code = status.HTTP_400_BAD_REQUEST if exc.status == 400 else status.HTTP_502_BAD_GATEWAY
        return Response({"detail": str(exc)}, status=code)
    except WeatherRateLimited as exc:
        return Response(
            {"detail": str(exc)},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(exc.retry_after)},
        )
    except WeatherError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
    return Response(result)
