// A real, optional 3D version of the benchmark family map. The generated
// isometric illustration remains the fallback when WebGL or the CDN is absent.
const figure = document.querySelector(".atlas-figure");
const canvas = document.querySelector("#atlas-canvas");
const resetButton = document.querySelector("#scene-reset");
const familyButtons = [...document.querySelectorAll("[data-family-filter]")];
const threeUrl =
  "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

async function mountAtlas() {
  if (!figure || !canvas || !familyButtons.length) return;

  try {
    const THREE = await import(threeUrl);
    const renderer = new THREE.WebGLRenderer({
      canvas,
      alpha: false,
      antialias: true,
      powerPreference: "low-power",
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.18;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#09252c");

    const camera = new THREE.OrthographicCamera(-6, 6, 3.4, -3.4, 0.1, 80);
    const target = new THREE.Vector3(0, 0.15, 0);
    let azimuth = 0;
    let elevation = 0.91;
    let distance = 13.2;
    let userRotated = false;

    function placeCamera() {
      camera.position.set(
        target.x + distance * Math.sin(elevation) * Math.sin(azimuth),
        target.y + distance * Math.cos(elevation),
        target.z + distance * Math.sin(elevation) * Math.cos(azimuth),
      );
      camera.lookAt(target);
    }

    scene.add(new THREE.HemisphereLight(0xb6f2dc, 0x102b30, 2.25));
    const keyLight = new THREE.DirectionalLight(0xffe7b2, 3.3);
    keyLight.position.set(-4, 9, 5);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.left = -8;
    keyLight.shadow.camera.right = 8;
    keyLight.shadow.camera.top = 7;
    keyLight.shadow.camera.bottom = -7;
    keyLight.shadow.camera.near = 0.5;
    keyLight.shadow.camera.far = 28;
    keyLight.shadow.bias = -0.00035;
    scene.add(keyLight);
    const rimLight = new THREE.DirectionalLight(0x52e4d1, 2.3);
    rimLight.position.set(5, 4, -6);
    scene.add(rimLight);

    const sea = new THREE.Mesh(
      new THREE.PlaneGeometry(48, 32),
      new THREE.MeshStandardMaterial({
        color: "#0b343c",
        roughness: 0.36,
        metalness: 0.24,
      }),
    );
    sea.rotation.x = -Math.PI / 2;
    sea.position.y = -0.18;
    sea.receiveShadow = true;
    scene.add(sea);

    function addSeaContour(rx, rz, opacity) {
      const points = [];
      for (let index = 0; index < 140; index += 1) {
        const angle = (index / 140) * Math.PI * 2;
        points.push(
          new THREE.Vector3(
            Math.cos(angle) * rx,
            -0.16,
            Math.sin(angle) * rz,
          ),
        );
      }
      const geometry = new THREE.BufferGeometry().setFromPoints(points);
      const line = new THREE.LineLoop(
        geometry,
        new THREE.LineBasicMaterial({
          color: "#4aa69c",
          transparent: true,
          opacity,
        }),
      );
      scene.add(line);
    }
    addSeaContour(5.25, 3.45, 0.2);
    addSeaContour(5.65, 3.8, 0.11);
    addSeaContour(6.1, 4.15, 0.06);

    let seed = 73191;
    function random() {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    }

    function shapeProfile(radius, seedValue, count = 12) {
      let localSeed = seedValue + 311;
      const next = () => {
        localSeed = (localSeed * 48271) % 2147483647;
        return (localSeed - 1) / 2147483646;
      };
      return Array.from({ length: count }, (_, index) => {
        const angle =
          (index / count) * Math.PI * 2 + (next() - 0.5) * 0.13;
        const reach = radius * (0.82 + next() * 0.34);
        return new THREE.Vector2(
          Math.cos(angle) * reach,
          Math.sin(angle) * reach * 0.78,
        );
      });
    }

    function makeShape(profile, scale) {
      const points = profile.map((point) => point.clone().multiplyScalar(scale));
      const midpoint = (left, right) =>
        new THREE.Vector2(
          (left.x + right.x) / 2,
          (left.y + right.y) / 2,
        );
      const shape = new THREE.Shape();
      shape.moveTo(
        midpoint(points.at(-1), points[0]).x,
        midpoint(points.at(-1), points[0]).y,
      );
      for (let index = 0; index < points.length; index += 1) {
        const point = points[index];
        const nextPoint = points[(index + 1) % points.length];
        const end = midpoint(point, nextPoint);
        shape.quadraticCurveTo(point.x, point.y, end.x, end.y);
      }
      shape.closePath();
      return shape;
    }

    function terrainMesh(profile, scale, height, depth, sideColor, topColor) {
      const geometry = new THREE.ExtrudeGeometry(makeShape(profile, scale), {
        depth,
        bevelEnabled: true,
        bevelThickness: 0.035,
        bevelSize: 0.035,
        bevelSegments: 2,
        curveSegments: 5,
      });
      geometry.rotateX(-Math.PI / 2);
      const mesh = new THREE.Mesh(geometry, [
        new THREE.MeshStandardMaterial({
          color: sideColor,
          roughness: 0.82,
          metalness: 0.08,
        }),
        new THREE.MeshStandardMaterial({
          color: topColor,
          roughness: 0.78,
          metalness: 0.06,
        }),
      ]);
      mesh.position.y = height;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      return mesh;
    }

    function addContour(group, profile, scale, height, color) {
      const points = makeShape(profile, scale).getPoints(72);
      const positions = points.map(
        (point) => new THREE.Vector3(point.x, height, -point.y),
      );
      const geometry = new THREE.BufferGeometry().setFromPoints(positions);
      const contour = new THREE.LineLoop(
        geometry,
        new THREE.LineBasicMaterial({
          color,
          transparent: true,
          opacity: 0.46,
        }),
      );
      contour.userData.family = group.userData.family;
      group.add(contour);
    }

    function glyphTexture(mark, color) {
      const surface = document.createElement("canvas");
      surface.width = 256;
      surface.height = 256;
      const context = surface.getContext("2d");
      const glow = context.createRadialGradient(128, 116, 18, 128, 128, 118);
      glow.addColorStop(0, "#24494a");
      glow.addColorStop(1, "#0b252d");
      context.fillStyle = glow;
      context.beginPath();
      context.arc(128, 128, 112, 0, Math.PI * 2);
      context.fill();
      context.lineWidth = 7;
      context.strokeStyle = color;
      context.globalAlpha = 0.82;
      context.stroke();
      context.globalAlpha = 1;
      context.fillStyle = color;
      context.font = "600 100px system-ui, sans-serif";
      context.textAlign = "center";
      context.textBaseline = "middle";
      context.fillText(mark, 128, 130, 190);
      const texture = new THREE.CanvasTexture(surface);
      texture.colorSpace = THREE.SRGBColorSpace;
      return texture;
    }

    function addTree(group, x, z, height, color) {
      const trunk = new THREE.Mesh(
        new THREE.CylinderGeometry(0.018, 0.026, height * 0.45, 5),
        new THREE.MeshStandardMaterial({ color: "#8e7652", roughness: 0.9 }),
      );
      trunk.position.set(x, 0.34 + height * 0.2, z);
      trunk.castShadow = true;
      group.add(trunk);
      const crown = new THREE.Mesh(
        new THREE.ConeGeometry(height * 0.25, height, 6),
        new THREE.MeshStandardMaterial({
          color,
          roughness: 0.86,
          emissive: color,
          emissiveIntensity: 0.05,
        }),
      );
      crown.position.set(x, 0.34 + height * 0.67, z);
      crown.castShadow = true;
      group.add(crown);
    }

    const families = familyButtons.map((button, index) => {
      const count = Number(button.dataset.familyCount);
      const color = new THREE.Color(button.dataset.familyColor);
      const angle =
        (index / familyButtons.length) * Math.PI * 2 - Math.PI / 2;
      const x = Math.cos(angle) * 3.85;
      const z = Math.sin(angle) * 2.2;
      const radius = 0.35 + Math.sqrt(count / 19) * 0.27;
      const root = new THREE.Group();
      root.position.set(x, 0, z);
      root.userData.family = button.dataset.familyFilter;
      scene.add(root);

      const profile = shapeProfile(radius, index + 9);
      const layers = [
        { scale: 1.15, y: 0.0, depth: 0.13, side: "#143d43", top: "#24575b" },
        { scale: 0.94, y: 0.1, depth: 0.15, side: "#496d52", top: "#749367" },
        {
          scale: 0.72,
          y: 0.23,
          depth: 0.17,
          side: color.clone().multiplyScalar(0.55),
          top: color,
        },
      ];
      const pickables = [];
      layers.forEach((layer) => {
        const mesh = terrainMesh(
          profile,
          layer.scale,
          layer.y,
          layer.depth,
          layer.side,
          layer.top,
        );
        mesh.userData.family = button.dataset.familyFilter;
        root.add(mesh);
        pickables.push(mesh);
      });

      [0.37, 0.49, 0.61].forEach((scale) =>
        addContour(root, profile, scale, 0.405, color),
      );

      const ring = new THREE.Mesh(
        new THREE.TorusGeometry(radius * 1.22, 0.018, 6, 64),
        new THREE.MeshBasicMaterial({
          color,
          transparent: true,
          opacity: 0.14,
          depthWrite: false,
        }),
      );
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.43;
      root.add(ring);

      const pedestal = new THREE.Mesh(
        new THREE.CylinderGeometry(0.065, 0.12, 0.22, 8),
        new THREE.MeshStandardMaterial({
          color: "#d5c59c",
          roughness: 0.48,
          metalness: 0.1,
        }),
      );
      pedestal.position.set(radius * 0.2, 0.48, radius * 0.18);
      pedestal.castShadow = true;
      root.add(pedestal);
      const beacon = new THREE.Mesh(
        new THREE.SphereGeometry(0.075, 16, 12),
        new THREE.MeshStandardMaterial({
          color,
          emissive: color,
          emissiveIntensity: 1.7,
          roughness: 0.24,
        }),
      );
      beacon.position.set(radius * 0.2, 0.63, radius * 0.18);
      beacon.castShadow = true;
      root.add(beacon);

      const sprite = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: glyphTexture(button.dataset.familyMark, button.dataset.familyColor),
          transparent: true,
          depthWrite: false,
          sizeAttenuation: true,
        }),
      );
      sprite.scale.set(0.55, 0.55, 1);
      sprite.position.set(-radius * 0.08, 0.9, -radius * 0.08);
      sprite.userData.family = button.dataset.familyFilter;
      root.add(sprite);
      pickables.push(sprite);

      const treeCount = 2 + Math.floor(random() * 3);
      for (let tree = 0; tree < treeCount; tree += 1) {
        const treeAngle = random() * Math.PI * 2;
        const treeReach = radius * (0.25 + random() * 0.38);
        addTree(
          root,
          Math.cos(treeAngle) * treeReach,
          Math.sin(treeAngle) * treeReach * 0.72,
          0.1 + random() * 0.12,
          tree % 2 ? "#47785d" : "#73945f",
        );
      }

      return {
        id: button.dataset.familyFilter,
        root,
        ring,
        color,
        x,
        z,
        radius,
        pickables,
      };
    });

    // A quiet route line gives the island group a shared geography.
    families.forEach((family, index) => {
      const next = families[(index + 1) % families.length];
      const start = new THREE.Vector3(
        family.x + Math.sign(next.x - family.x) * family.radius * 0.68,
        -0.04,
        family.z + Math.sign(next.z - family.z) * family.radius * 0.35,
      );
      const end = new THREE.Vector3(
        next.x - Math.sign(next.x - family.x) * next.radius * 0.68,
        -0.04,
        next.z - Math.sign(next.z - family.z) * next.radius * 0.35,
      );
      const middle = start.clone().add(end).multiplyScalar(0.5);
      middle.y = -0.015;
      const route = new THREE.QuadraticBezierCurve3(start, middle, end);
      const geometry = new THREE.BufferGeometry().setFromPoints(
        route.getPoints(28),
      );
      scene.add(
        new THREE.Line(
          geometry,
          new THREE.LineBasicMaterial({
            color: "#67d7bd",
            transparent: true,
            opacity: 0.3,
          }),
        ),
      );
    });

    // Small luminous markers make the central channel read as a shared fjord.
    const centerBeacon = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.18, 0),
      new THREE.MeshStandardMaterial({
        color: "#e9c477",
        emissive: "#d88c62",
        emissiveIntensity: 0.7,
        roughness: 0.35,
      }),
    );
    centerBeacon.position.set(0, 0.16, 0);
    scene.add(centerBeacon);

    const motes = [];
    for (let index = 0; index < 75; index += 1) {
      motes.push(
        (random() - 0.5) * 12,
        -0.11,
        (random() - 0.5) * 8,
      );
    }
    const moteGeometry = new THREE.BufferGeometry();
    moteGeometry.setAttribute(
      "position",
      new THREE.Float32BufferAttribute(motes, 3),
    );
    scene.add(
      new THREE.Points(
        moteGeometry,
        new THREE.PointsMaterial({
          color: "#afe5cf",
          size: 0.025,
          transparent: true,
          opacity: 0.36,
        }),
      ),
    );

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const pickables = families.flatMap((family) => family.pickables);
    let hovered = null;
    let visible = false;
    let frameId = 0;
    let dragging = null;
    let reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;

    function resize() {
      const bounds = figure.getBoundingClientRect();
      const width = Math.max(1, Math.floor(bounds.width));
      const height = Math.max(1, Math.floor(bounds.height));
      const aspect = width / height;
      const viewWidth = aspect > 1.55 ? 13.1 : 10.8;
      const viewHeight = viewWidth / aspect;
      if (!userRotated) azimuth = aspect < 1.15 ? 0.5 : 0;
      camera.left = -viewWidth / 2;
      camera.right = viewWidth / 2;
      camera.top = viewHeight / 2;
      camera.bottom = -viewHeight / 2;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
      placeCamera();
      draw();
    }

    function draw(time = 0) {
      const elapsed = time * 0.001;
      families.forEach((family, index) => {
        const active = family.id === hovered;
        const selected = familyButtons.some(
          (button) =>
            button.dataset.familyFilter === family.id &&
            button.getAttribute("aria-pressed") === "true",
        );
        const emphasis = active || selected;
        const targetScale = emphasis ? 1.11 : 1;
        family.root.scale.lerp(
          new THREE.Vector3(targetScale, targetScale, targetScale),
          0.14,
        );
        family.root.position.y =
          reducedMotion || !visible
            ? 0
            : Math.sin(elapsed * 0.8 + index * 0.63) * 0.012;
        family.ring.material.opacity = emphasis ? 0.72 : 0.14;
        family.ring.scale.setScalar(emphasis ? 1.08 : 1);
      });
      centerBeacon.rotation.y = reducedMotion ? 0 : elapsed * 0.12;
      renderer.render(scene, camera);
      frameId = 0;
      if (visible && !reducedMotion) frameId = requestAnimationFrame(draw);
    }

    function requestDraw() {
      if (visible && !reducedMotion) {
        if (!frameId) frameId = requestAnimationFrame(draw);
      } else {
        draw(performance.now());
      }
    }

    document.addEventListener("fjord:filter-change", requestDraw);

    function setPointer(event) {
      const bounds = canvas.getBoundingClientRect();
      pointer.x = ((event.clientX - bounds.left) / bounds.width) * 2 - 1;
      pointer.y = -((event.clientY - bounds.top) / bounds.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hit = raycaster
        .intersectObjects(pickables, false)
        .find((intersection) => intersection.object.userData.family);
      return hit?.object.userData.family || null;
    }

    canvas.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      dragging = {
        x: event.clientX,
        y: event.clientY,
        azimuth,
        elevation,
        moved: false,
      };
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener("pointermove", (event) => {
      if (dragging) {
        const dx = event.clientX - dragging.x;
        const dy = event.clientY - dragging.y;
        if (Math.abs(dx) + Math.abs(dy) > 5) dragging.moved = true;
        if (dragging.moved) {
          azimuth = dragging.azimuth - dx * 0.006;
          elevation = Math.max(
            0.48,
            Math.min(
              1.25,
              dragging.elevation +
                (event.pointerType === "touch" ? 0 : dy * 0.004),
            ),
          );
          placeCamera();
          userRotated = true;
          canvas.classList.add("is-dragging");
          requestDraw();
        }
        return;
      }

      hovered = setPointer(event);
      const familyButton = familyButtons.find(
        (button) => button.dataset.familyFilter === hovered,
      );
      familyButtons.forEach((button) =>
        button.classList.toggle("map-hover", button === familyButton),
      );
      canvas.style.cursor = hovered ? "pointer" : "grab";
      document.dispatchEvent(
        new CustomEvent("fjord:hover-family", {
          detail: { family: hovered },
        }),
      );
      requestDraw();
    });
    canvas.addEventListener("pointerup", (event) => {
      if (dragging && !dragging.moved) {
        const family = setPointer(event);
        if (family) {
          document.dispatchEvent(
            new CustomEvent("fjord:select-family", {
              detail: { family },
            }),
          );
        }
      }
      dragging = null;
      canvas.classList.remove("is-dragging");
      requestDraw();
    });
    canvas.addEventListener("pointercancel", () => {
      dragging = null;
      canvas.classList.remove("is-dragging");
    });
    canvas.addEventListener("pointerleave", () => {
      if (dragging) return;
      hovered = null;
      canvas.style.cursor = "grab";
      familyButtons.forEach((button) => button.classList.remove("map-hover"));
      document.dispatchEvent(
        new CustomEvent("fjord:hover-family", { detail: { family: null } }),
      );
      requestDraw();
    });

    resetButton.addEventListener("click", () => {
      userRotated = false;
      azimuth =
        canvas.clientWidth / Math.max(1, canvas.clientHeight) < 1.15 ? 0.5 : 0;
      elevation = 0.91;
      placeCamera();
      requestDraw();
    });

    const visibility = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      if (visible) requestDraw();
      else if (frameId) {
        cancelAnimationFrame(frameId);
        frameId = 0;
      }
    });
    visibility.observe(figure);

    document.addEventListener("visibilitychange", () => {
      if (document.hidden && frameId) {
        cancelAnimationFrame(frameId);
        frameId = 0;
      } else {
        requestDraw();
      }
    });

    const motionPreference = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    );
    motionPreference.addEventListener?.("change", (event) => {
      reducedMotion = event.matches;
      requestDraw();
    });

    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(figure);
    placeCamera();
    resize();
    figure.classList.add("scene-live");
    resetButton.hidden = false;
    requestDraw();
  } catch {
    // Keep the generated illustration and HTML family index fully usable.
    figure.classList.add("scene-fallback");
    canvas.hidden = true;
    resetButton.hidden = true;
    figure.querySelector(".scene-hint").innerHTML =
      "<i></i> Illustrated map <b>·</b> Use the family index";
  }
}

mountAtlas();
