// Prosper-generated shim: bridges the classic UMD Phaser global
// (loaded via a blocking <script> tag before any module runs)
// to both import styles units use: `import Phaser from 'phaser'`
// (default) and `import * as Phaser from 'phaser'` (namespace —
// needs each sub-namespace, e.g. Phaser.Events, re-exported by
// NAME, since an ES namespace object only ever reflects a
// module's own static exports, never an arbitrary object's
// properties).
const Phaser = typeof window !== 'undefined' ? window.Phaser : undefined;
export const Actions = Phaser ? Phaser.Actions : undefined;
export const Animations = Phaser ? Phaser.Animations : undefined;
export const BlendModes = Phaser ? Phaser.BlendModes : undefined;
export const Cache = Phaser ? Phaser.Cache : undefined;
export const Cameras = Phaser ? Phaser.Cameras : undefined;
export const Core = Phaser ? Phaser.Core : undefined;
export const Class = Phaser ? Phaser.Class : undefined;
export const Create = Phaser ? Phaser.Create : undefined;
export const Curves = Phaser ? Phaser.Curves : undefined;
export const Data = Phaser ? Phaser.Data : undefined;
export const Display = Phaser ? Phaser.Display : undefined;
export const DOM = Phaser ? Phaser.DOM : undefined;
export const Events = Phaser ? Phaser.Events : undefined;
export const FX = Phaser ? Phaser.FX : undefined;
export const Game = Phaser ? Phaser.Game : undefined;
export const GameObjects = Phaser ? Phaser.GameObjects : undefined;
export const Geom = Phaser ? Phaser.Geom : undefined;
export const Input = Phaser ? Phaser.Input : undefined;
export const Loader = Phaser ? Phaser.Loader : undefined;
export const Math = Phaser ? Phaser.Math : undefined;
export const Physics = Phaser ? Phaser.Physics : undefined;
export const Plugins = Phaser ? Phaser.Plugins : undefined;
export const Renderer = Phaser ? Phaser.Renderer : undefined;
export const Scale = Phaser ? Phaser.Scale : undefined;
export const ScaleModes = Phaser ? Phaser.ScaleModes : undefined;
export const Scene = Phaser ? Phaser.Scene : undefined;
export const Scenes = Phaser ? Phaser.Scenes : undefined;
export const Structs = Phaser ? Phaser.Structs : undefined;
export const Textures = Phaser ? Phaser.Textures : undefined;
export const Tilemaps = Phaser ? Phaser.Tilemaps : undefined;
export const Time = Phaser ? Phaser.Time : undefined;
export const Tweens = Phaser ? Phaser.Tweens : undefined;
export const Utils = Phaser ? Phaser.Utils : undefined;
export const Sound = Phaser ? Phaser.Sound : undefined;
export const VERSION = Phaser ? Phaser.VERSION : undefined;
export const AUTO = Phaser ? Phaser.AUTO : undefined;
export const CANVAS = Phaser ? Phaser.CANVAS : undefined;
export const WEBGL = Phaser ? Phaser.WEBGL : undefined;
export const HEADLESS = Phaser ? Phaser.HEADLESS : undefined;
export const FOREVER = Phaser ? Phaser.FOREVER : undefined;
export const NONE = Phaser ? Phaser.NONE : undefined;
export const UP = Phaser ? Phaser.UP : undefined;
export const DOWN = Phaser ? Phaser.DOWN : undefined;
export const LEFT = Phaser ? Phaser.LEFT : undefined;
export const RIGHT = Phaser ? Phaser.RIGHT : undefined;
export default Phaser;
