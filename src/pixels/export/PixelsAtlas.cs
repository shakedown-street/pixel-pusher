using System;
using UnityEngine;

// Copy once into Assets/. Pass the exported .unity.json as a TextAsset.
[Serializable]
public class PixelsAtlas
{
    public string image;
    public int[] size;
    public Asset[] assets;

    public static PixelsAtlas Load(TextAsset manifest)
    {
        return JsonUtility.FromJson<PixelsAtlas>(manifest.text);
    }

    [Serializable]
    public class Asset
    {
        public string id;
        public int[] size, offset, pivot;
        public Anchor[] anchors;
        public CollisionBox[] collisions;
        public float fps;
        public Frame[] frames;
    }

    [Serializable]
    public class Anchor { public string name; public int[] point; }

    [Serializable]
    public class CollisionBox { public int[] rect; }

    [Serializable]
    public class FrameEvent { public int tick; public string name; }

    [Serializable]
    public class Frame
    {
        public string id;
        public int[] rect;
        public float[] pivot;
        public int ticks;
        public FrameEvent[] events;

        public Sprite CreateSprite(Texture2D texture, float pixelsPerUnit = 100f)
        {
            var bounds = new Rect(rect[0], rect[1], rect[2], rect[3]);
            var origin = new Vector2(pivot[0], pivot[1]);
            var sprite = Sprite.Create(texture, bounds, origin, pixelsPerUnit, 0, SpriteMeshType.FullRect);
            sprite.name = id;
            return sprite;
        }
    }
}
