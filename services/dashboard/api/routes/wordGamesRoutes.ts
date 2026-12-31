import express, { Request, Response } from 'express';
import WordGamesController from '../controllers/wordGamesController';
import { requireAuth } from '../middleware/authMiddleware';

const router = express.Router();
const wordGamesController = new WordGamesController();

/**
 * @openapi
 * tags:
 *   name: WordGames
 *   description: Solvers and helpers for popular word and puzzle games
 */

// Word games status endpoint (check if executable is available)
/**
 * @openapi
 * /api/wordgames/status:
 *   get:
 *     summary: Verify availability of wordgames backend engine
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Status payload
 */
router.get('/wordgames/status', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.getStatus(req, res));

// Letter Boxed solver endpoint
/**
 * @openapi
 * /api/wordgames/letterboxed:
 *   post:
 *     summary: Solve NYT Letter Boxed puzzle
 *     description: Finds 1- and 2-word solutions that use all letters across the 4 sides of the box.
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *             required:
 *               - sides
 *             properties:
 *               sides:
 *                 type: array
 *                 description: Array of 4 strings, each containing the 3 letters on one side of the box.
 *                 items:
 *                   type: string
 *                 example: ["abc", "def", "ghi", "jkl"]
 *     responses:
 *       200:
 *         description: Solutions payload
 */
router.post('/wordgames/letterboxed', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.solveLetterBoxed(req, res));

// Spelling Bee solver endpoint
/**
 * @openapi
 * /api/wordgames/spellingbee:
 *   post:
 *     summary: Solve NYT Spelling Bee puzzle
 *     description: Returns all valid words containing `centerLetter` using only `centerLetter` and `outerLetters`.
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *             required:
 *               - centerLetter
 *               - outerLetters
 *             properties:
 *               centerLetter:
 *                 type: string
 *                 description: Single required center letter (lowercase).
 *                 example: "a"
 *               outerLetters:
 *                 type: array
 *                 description: Array of the 6 outer letters (lowercase).
 *                 items:
 *                   type: string
 *                 example: ["b", "c", "d", "e", "f", "g"]
 *     responses:
 *       200:
 *         description: Solutions payload
 */
router.post('/wordgames/spellingbee', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.solveSpellingBee(req, res));

// Wordle solver endpoint
/**
 * @openapi
 * /api/wordgames/wordle:
 *   post:
 *     summary: Solve Wordle puzzle
 *     description: >
 *       Returns possible target words and top recommended next guesses ranked by entropy.
 *       `guesses` and `results` MUST be arrays of the exact same length.
 *       Pass empty arrays (`[]`, `[]`) to get the best opening guesses.
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *             required: [guesses, results]
 *             properties:
 *               guesses:
 *                 type: array
 *                 description: Previously guessed 5-letter words (lowercase).
 *                 items:
 *                   type: string
 *                 example: ["crane"]
 *               results:
 *                 type: array
 *                 description: >
 *                   Feedback matrix matching `guesses` (array of number arrays, same length as `guesses`).
 *                   Each inner array has one integer per letter: 0=gray (absent), 1=yellow (wrong spot), 2=green (correct spot).
 *                 items:
 *                   type: array
 *                   items:
 *                     type: integer
 *                     enum: [0, 1, 2]
 *                 example: [[0, 0, 0, 0, 2]]
 *     responses:
 *       200:
 *         description: Solutions payload
 */
router.post('/wordgames/wordle', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.solveWordle(req, res));

// Mastermind solver endpoint
/**
 * @openapi
 * /api/wordgames/mastermind:
 *   post:
 *     summary: Solve Mastermind board game
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *     responses:
 *       200:
 *         description: Next guess recommendation
 */
router.post('/wordgames/mastermind', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.solveMastermind(req, res));

// Dungleon solver endpoint
/**
 * @openapi
 * /api/wordgames/dungleon:
 *   post:
 *     summary: Solve Dungleon puzzle
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *     responses:
 *       200:
 *         description: Recommendations payload
 */
router.post('/wordgames/dungleon', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.solveDungleon(req, res));

// Hangman solver endpoint
/**
 * @openapi
 * /api/wordgames/hangman:
 *   post:
 *     summary: Solve Hangman word puzzle
 *     description: Returns matching candidate words and the best next letter to guess.
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *             required:
 *               - pattern
 *             properties:
 *               pattern:
 *                 type: string
 *                 description: Current word pattern using `_` for unknown letters.
 *                 example: "_a__e"
 *               guesses:
 *                 type: string
 *                 description: String of letters already guessed (both correct and incorrect).
 *                 example: "aei"
 *     responses:
 *       200:
 *         description: Next letter recommendation
 */
router.post('/wordgames/hangman', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.solveHangman(req, res));

// Poople solver endpoint
/**
 * @openapi
 * /api/wordgames/poople:
 *   post:
 *     summary: Solve Poople word ladder puzzle
 *     description: Finds shortest word-ladder paths changing one letter at a time from `startWord` to `endWord`.
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *             required:
 *               - startWord
 *             properties:
 *               startWord:
 *                 type: string
 *                 description: Starting word (lowercase).
 *                 example: "iced"
 *               endWord:
 *                 type: string
 *                 description: Target word (lowercase, same length as `startWord`).
 *                 example: "poop"
 *     responses:
 *       200:
 *         description: Solutions payload
 */
router.post('/wordgames/poople', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.solvePoople(req, res));

// Load results from file (pagination) - supports all game types
/**
 * @openapi
 * /api/wordgames/load:
 *   post:
 *     summary: Load paginate results history of games
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *     responses:
 *       200:
 *         description: Page data payload
 */
router.post('/wordgames/load', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.loadResults(req, res));

// Cancel active solve process
/**
 * @openapi
 * /api/wordgames/cancel:
 *   post:
 *     summary: Cancel active solve process for current user
 *     tags: [WordGames]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Cancel success message
 */
router.post('/wordgames/cancel', requireAuth('dashboard-wordgames-user'), (req: Request, res: Response) => wordGamesController.cancelSolve(req, res));

export default router;
