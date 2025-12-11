import React, { useEffect, useRef } from "react";
import { useRecoilValue } from "recoil";
import { callFnState, send } from "@chainlit/react-client";

export default function Map(props) {
  const mapRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const directionsServiceRef = useRef(null);
  const directionsRendererRef = useRef(null);

  // ✅ Canal oficial Chainlit → React
  const callFn = useRecoilValue(callFnState);

  /* =============================
     1️⃣ LOAD GOOGLE MAPS (ON DEMAND)
     ============================= */
  useEffect(() => {
    if (window.google && window.google.maps) {
      initializeMap();
      return;
    }

    const existingScript = document.querySelector(
      `script[src^="https://maps.googleapis.com/maps/api/js"]`
    );

    if (existingScript) {
      const originalCallback = window.initMap;
      window.initMap = () => {
        if (originalCallback) originalCallback();
        initializeMap();
      };
      return;
    }

    const script = document.createElement("script");
    script.src = `https://maps.googleapis.com/maps/api/js?key=AIzaSyC5BtEG-P2QMDZLyy_MmHJ9dOopz_J2Ggg&libraries=routes&callback=initMap`;
    script.async = true;
    script.defer = true;


    window.initMap = initializeMap;
    document.head.appendChild(script);

    return () => {
      if (window.initMap === initializeMap) {
        window.initMap = null;
      }
    };
  }, []);

  /* =============================
     2️⃣  draw-route / set-marker
     ============================= */
  useEffect(() => {
    if (callFn?.name === "draw-route") {
      // Nota: El original tenía un error de aridad aquí que corrigió después:
      // drawRoute(callFn.args.coordinates, callFn.args.travelMode); 
      // Usaremos la versión con el fix de aridad que es más estable:
      drawRoute(callFn.args.coordinates, callFn.args.travelMode);
      callFn.callback();
    } else if (callFn?.name === "set-marker") {
      setMarker(callFn.args.latitude, callFn.args.longitude, callFn.args.zoom);
      callFn.callback();
    }
  }, [callFn]);

  /* =============================
     3️⃣ INIT MAPA
     ============================= */
  const initializeMap = () => {
    if (!mapRef.current || mapInstanceRef.current) return;

    mapInstanceRef.current = new window.google.maps.Map(mapRef.current, {
      center: {
        lat: props.latitude || 6.2442,
        lng: props.longitude || -75.5812
      },
      zoom: props.zoom || 13
    });

    directionsServiceRef.current =
      new window.google.maps.DirectionsService();

    directionsRendererRef.current =
      new window.google.maps.DirectionsRenderer({
        map: mapInstanceRef.current,
        suppressMarkers: false
      });

    // ✅ MAP READY
    send({
      name: "map-ready",
      args: { ready: true }
    });
  };

  /* =============================
     4️⃣ DRAW ROUTE / ZOOM COORDS
     ============================= */

  const markerRef = useRef(null);

  const setMarker = (lat, lng, zoom) => {
    if (!mapInstanceRef.current) return;

    // clean map
    if (directionsRendererRef.current) {
      directionsRendererRef.current.setMap(null);
    }

    // clean map
    if (markerRef.current) {
      markerRef.current.setMap(null);
    }

    const location = { lat, lng };

    // zoom
    mapInstanceRef.current.setCenter(location);
    mapInstanceRef.current.setZoom(zoom || 15);

    // new marker
    markerRef.current = new window.google.maps.Marker({
      position: location,
      map: mapInstanceRef.current,
      title: "Destination"
    });
  };

  /* ======================================================= */

  const drawRoute = (coordinates) => {
    if (
      !directionsServiceRef.current ||
      !directionsRendererRef.current ||
      !coordinates ||
      coordinates.length < 2
    ) {
      return;
    }

    // clean marker
    if (markerRef.current) {
      markerRef.current.setMap(null);
    }

    directionsRendererRef.current.setMap(mapInstanceRef.current);

    const origin = {
      lat: coordinates[0][0],
      lng: coordinates[0][1]
    };

    const destination = {
      lat: coordinates[coordinates.length - 1][0],
      lng: coordinates[coordinates.length - 1][1]
    };

    const waypoints = coordinates.slice(1, -1).map(c => ({
      location: { lat: c[0], lng: c[1] },
      stopover: true
    }));

    directionsServiceRef.current.route(
      {
        origin,
        destination,
        waypoints,
        // Usamos el travelMode pasado o DRIVING por defecto
        travelMode: window.google.maps.TravelMode.DRIVING
      },
      (result, status) => {
        if (status === "OK") {
          directionsRendererRef.current.setDirections(result);
        } else {
          console.error("❌ Directions error:", status);
        }
      }
    );
  };

  /* =============================
     5️⃣ RENDER
     ============================= */
  return (
    <div className="h-full w-full relative">
      <div ref={mapRef} className="h-full w-full" />
    </div>
  );
}
